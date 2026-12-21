"""Portable document-generation CLI; legacy template management is dependency-free."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import stat
import tempfile
import zipfile

SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
VERSION = re.compile(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)")
HEX = re.compile(r"[0-9a-f]{64}")
PROFILES = ("standalone", "executive-summary", "incident")
PUBLIC = ("standard", "corporate")
MAX_FILE = 16 * 1024 * 1024
MAX_PACK = 32 * 1024 * 1024
MAX_MEMBERS = 128
DEFAULT_ROOT = Path(__file__).resolve().parents[3] / "templates" / "document-generation"


class TemplateError(ValueError):
    """Invalid or missing template; callers must not silently fall back."""


def require(condition, message):
    if not condition:
        raise TemplateError(message)


def strict_json(path, parse_float=float):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "Duplicate JSON property")
            result[key] = value
        return result

    require(path.is_file() and path.stat().st_size <= MAX_FILE, f"Missing or oversized JSON: {path.name}")
    result = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=pairs, parse_float=parse_float,
                        parse_constant=lambda value: (_ for _ in ()).throw(TemplateError("Non-finite JSON value")))
    require(isinstance(result, dict), f"Expected JSON object: {path.name}")
    return result


def portable_parts(name):
    # Reject platform aliases, drive letters and Windows reserved device names even on Linux.
    require(isinstance(name, str) and len(name) <= 240, "Invalid asset path")
    parts = name.split("/")
    reserved = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))}
    require(all(re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]*", p) and
                not p.endswith(".") and p.split(".")[0].lower() not in reserved
                for p in parts), "Unsafe asset path")
    return parts


def safe_path(root, name):
    """Disallow links and resolved path escapes at every component, including junctions."""
    root = Path(root)
    require(not root.is_symlink() and (not root.exists() or root.resolve() == root.absolute()),
            "Template root must not be a link or junction")
    path = root
    for part in portable_parts(name):
        path = path / part
        require(not path.is_symlink() and (not path.exists() or path.resolve() == path.absolute()),
                "Template paths must not be links or junctions")
    return path


def allowed_file(name):
    parts = portable_parts(name)
    suffix = PurePosixPath(name).suffix.lower()
    # Font binaries and their licence notices are private data assets, never
    # executable package resources. Restrict them to the dedicated font folder.
    return name in {"manifest.json", "style.json", "README.md"} or (
        len(parts) >= 2 and parts[0] == "assets" and suffix in {".png", ".jpg", ".jpeg"}) or (
        len(parts) == 3 and parts[:2] == ["assets", "fonts"] and suffix in {".ttf", ".txt"})


def style_identity(style, template_id):
    require(style.get("schemaVersion") == 2 and style.get("id") == template_id,
            "Unsupported style schema or template ID mismatch")
    version = style.get("templateVersion")
    require(isinstance(version, str) and VERSION.fullmatch(version), "Invalid template version")
    require(isinstance(style.get("name"), str) and style["name"].strip(), "Missing template name")
    require(isinstance(style.get("logo"), dict) and isinstance(style["logo"].get("enabled"), bool),
            "Invalid logo configuration")
    return version


def validate_private(directory, template_id):
    directory = Path(directory)
    manifest = strict_json(safe_path(directory, "manifest.json"))
    require(manifest.get("schemaVersion") == 1 and manifest.get("id") == template_id and
            manifest.get("visibility") == "private", "Invalid private manifest identity")
    files = manifest.get("files")
    require(isinstance(files, dict) and "style.json" in files and len(files) < MAX_MEMBERS,
            "Missing or invalid manifest files")
    seen = set()
    total = 0
    for name, checksum in files.items():
        require(allowed_file(name) and name != "manifest.json" and name.casefold() not in seen,
                "Invalid or duplicate manifest file")
        seen.add(name.casefold())
        require(isinstance(checksum, str) and HEX.fullmatch(checksum), "Invalid manifest checksum")
        path = safe_path(directory, name)
        require(path.is_file() and path.stat().st_size <= MAX_FILE, f"Missing or oversized asset: {name}")
        total += path.stat().st_size
        require(total <= MAX_PACK, "Private template exceeds size limit")
        require(hashlib.sha256(path.read_bytes()).hexdigest() == checksum, f"Checksum mismatch: {name}")
    actual = set()
    for path in directory.rglob("*"):
        rel = path.relative_to(directory).as_posix()
        safe_path(directory, rel)
        if path.is_file():
            actual.add(rel)
        else:
            require(path.is_dir(), "Unsupported template filesystem entry")
    require(actual == set(files) | {"manifest.json"}, "Undeclared files in private template")
    style = strict_json(safe_path(directory, "style.json"))
    version = style_identity(style, template_id)
    require(manifest.get("templateVersion") == version, "Manifest/style version mismatch")
    if style["logo"]["enabled"]:
        asset = style["logo"].get("asset")
        require(isinstance(asset, str) and asset in files and asset.startswith("assets/"),
                "Logo is missing from manifest")
    if "editorial" in style:
        # Legacy packages remain dependency-free. New editorial packages must
        # validate the actual font/image data as well as manifest checksums.
        from editorial_style import validate_editorial
        try:
            validate_editorial(style, directory, files)
        except ImportError as error:
            raise TemplateError("Editorial validation requires rendering dependencies; see doctor/requirements.txt") from error
    return style


def validate_name(name):
    require(isinstance(name, str), "Template name must be a string")
    if name in PUBLIC:
        return name, False
    require(name.startswith("private/") and SLUG.fullmatch(name[8:]), "Unknown template identifier")
    return name[8:], True


def load_template(root, name):
    template_id, private = validate_name(name)
    directory = safe_path(root, name)
    alias = None
    if private and not directory.exists():
        # A physical template always wins. Only an absent private slug may be
        # resolved through operator-owned aliases, and aliases cannot chain.
        target = read_settings(root)["aliases"].get(name)
        if target is not None:
            alias = name
            name = target
            template_id, _ = validate_name(name)
            directory = safe_path(root, name)
    if private:
        style = validate_private(directory, template_id)
    else:
        style = strict_json(safe_path(directory, "style.json"))
        style_identity(style, template_id)
        require(not style["logo"]["enabled"], "Built-in public style must not include a logo")
        require("editorial" not in style, "Editorial bundled assets require a private manifest")
    return {"id": name, "version": style["templateVersion"], "stylePath": str(directory / "style.json"),
            "private": private, "style": style, **({"alias": alias} if alias else {})}


def read_settings(root):
    path = safe_path(root, "private/settings.json")
    if not path.exists():
        return {"schemaVersion": 1, "defaults": {}, "aliases": {}}
    obj = strict_json(path)
    require(obj.get("schemaVersion") == 1 and isinstance(obj.get("defaults"), dict), "Invalid private settings")
    for profile, name in obj["defaults"].items():
        require(profile in PROFILES, "Unknown default profile")
        validate_name(name)
    aliases = obj.get("aliases", {})
    require(isinstance(aliases, dict), "Invalid private aliases")
    for alias, target in aliases.items():
        require(validate_name(alias)[1] and validate_name(target)[1], "Aliases must be private identifiers")
        require(alias != target and target not in aliases, "Private aliases cannot chain or point to themselves")
    return {**obj, "aliases": aliases}


def read_defaults(root):
    return read_settings(root)["defaults"]


def resolve_template(root, profile, explicit=None):
    require(profile in PROFILES, "Unknown document profile")
    # Explicit selection bypasses even broken machine-local configuration.
    if explicit is not None:
        selected, source = explicit, "explicit"
    else:
        configured = read_defaults(root).get(profile)
        selected = configured if configured is not None else ("corporate" if profile == "incident" else "standard")
        source = "configured" if configured is not None else "built-in"
    return {**load_template(root, selected), "profile": profile, "source": source}


def list_templates(root):
    names = list(PUBLIC)
    private = safe_path(root, "private")
    if private.exists():
        require(private.is_dir(), "Private template directory is not a directory")
        names.extend("private/" + p.name for p in sorted(private.iterdir()) if p.is_dir() and SLUG.fullmatch(p.name))
    # Invalid packages and settings are visible rather than silently omitted.
    results = []
    try:
        # Physical templates are listed exactly once, even if an operator
        # accidentally gives an alias the same slug.
        names.extend(alias for alias in sorted(read_settings(root)["aliases"]) if alias not in names)
    except (TemplateError, OSError, ValueError) as error:
        results.append({"id": "private/settings.json", "error": str(error)})
    for name in names:
        try:
            item = load_template(root, name)
            results.append({k: v for k, v in item.items() if k != "style"})
        except (TemplateError, OSError, ValueError) as error:
            results.append({"id": name, "error": str(error)})
    return results


def install_template(root, archive):
    private = safe_path(root, "private")
    private.mkdir(parents=True, exist_ok=True)
    require(archive.is_file() and archive.stat().st_size <= MAX_PACK, "Missing or oversized archive")
    # Inspect before extraction. No extractall(): write only declared portable regular-file paths.
    with zipfile.ZipFile(archive) as pack:
        entries = pack.infolist()
        require(0 < len(entries) <= MAX_MEMBERS, "Invalid archive entry count")
        names, ids, total = set(), set(), 0
        with tempfile.TemporaryDirectory(prefix=".install-", dir=private) as temp:
            temporary = Path(temp)
            for entry in entries:
                raw = entry.filename.rstrip("/") if entry.is_dir() else entry.filename
                parts = portable_parts(raw)
                require(SLUG.fullmatch(parts[0]), "Invalid archive template ID")
                ids.add(parts[0])
                require(raw.casefold() not in names, "Duplicate archive path")
                names.add(raw.casefold())
                mode = stat.S_IFMT(entry.external_attr >> 16)
                require(mode in (0, stat.S_IFDIR if entry.is_dir() else stat.S_IFREG),
                        "Archive contains a non-regular file or symlink")
                require(not entry.flag_bits & 1, "Encrypted archives are unsupported")
                if entry.is_dir():
                    require(entry.file_size == 0, "Invalid directory entry")
                    continue
                require(len(parts) >= 2 and allowed_file("/".join(parts[1:])), "Unsupported archive file")
                total += entry.file_size
                require(entry.file_size <= MAX_FILE and total <= MAX_PACK, "Archive exceeds size limits")
                target = safe_path(temporary, raw)
                target.parent.mkdir(parents=True, exist_ok=True)
                with pack.open(entry) as source, target.open("xb") as dest:
                    data = source.read(MAX_FILE + 1)
                    require(len(data) == entry.file_size and len(data) <= MAX_FILE, "Invalid archive size")
                    dest.write(data)
            require(len(ids) == 1, "Archive must contain exactly one template")
            template_id = ids.pop()
            staged = safe_path(temporary, template_id)
            validate_private(staged, template_id)
            destination = safe_path(private, template_id)
            require(not destination.exists(), "Template already installed; back up and remove it before replacement")
            # Move only after full verification; existing installation remains untouched on failure.
            staged.rename(destination)
    return load_template(root, "private/" + template_id)


def set_default(root, profile, template):
    require(profile in PROFILES, "Unknown profile")
    selected = load_template(root, template)
    settings = read_settings(root)
    # Pin a canonical identifier so future edits to aliases do not change
    # existing profile choices unexpectedly.
    settings["defaults"][profile] = selected["id"]
    path = safe_path(root, "private/settings.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
        json.dump(settings, handle, indent=2)
        handle.write("\n")
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
    return resolve_template(root, profile)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--templates-root", type=Path, default=DEFAULT_ROOT)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list-templates")
    resolve = commands.add_parser("resolve-template")
    resolve.add_argument("--profile", choices=PROFILES, default="standalone")
    resolve.add_argument("--template")
    install = commands.add_parser("install-template")
    install.add_argument("--archive", required=True, type=Path)
    default = commands.add_parser("set-default")
    default.add_argument("--profile", required=True, choices=PROFILES)
    default.add_argument("--template", required=True)
    commands.add_parser("doctor")
    validate = commands.add_parser("validate-style")
    validate.add_argument("--style", required=True, type=Path)
    inspect = commands.add_parser("inspect-reference")
    inspect.add_argument("--pdf", required=True, type=Path)
    inspect.add_argument("--output-dir", required=True, type=Path)
    generate = commands.add_parser("render")
    generate.add_argument("--input", required=True, type=Path)
    generate.add_argument("--format", required=True, choices=("pdf","docx","both"))
    generate.add_argument("--output-dir", required=True, type=Path)
    generate.add_argument("--basename")
    generate.add_argument("--max-pdf-pages", type=int, help="Reject the staged render if its PDF exceeds this page count")
    generate.add_argument("--profile", choices=PROFILES, default="standalone")
    explicit = generate.add_mutually_exclusive_group()
    explicit.add_argument("--template")
    explicit.add_argument("--style", type=Path)
    explicit.add_argument("--reference", type=Path)
    generate.add_argument("--project-root", type=Path)
    generate.add_argument("--framework-root", type=Path)
    generate.add_argument("--cache-dir", type=Path)
    args = parser.parse_args(argv)
    root = args.templates_root.absolute()
    try:
        if args.command == "list-templates":
            result = list_templates(root)
        elif args.command == "resolve-template":
            result = resolve_template(root, args.profile, args.template)
        elif args.command == "install-template":
            result = install_template(root, args.archive)
        elif args.command == "set-default":
            result = set_default(root, args.profile, args.template)
        else:
            from render_engine import doctor, preflight, render
            if args.command == "doctor":
                result = doctor()
            elif args.command == "render":
                result = render(args, root)
            else:
                preflight()
                from input_model import validate_style
                standard = load_template(root, "standard")["style"]
                if args.command == "validate-style":
                    path = args.style.resolve(strict=True)
                    result = {"style": validate_style(strict_json(path), path.parent, standard), "validation": "passed"}
                else:
                    from reference_pdf import inspect_reference
                    result = inspect_reference(args.pdf, args.output_dir.resolve(), standard)
    except (ValueError, OSError, zipfile.BadZipFile, RuntimeError, ImportError) as error:
        parser.exit(2, f"Template error: {error}\n")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
