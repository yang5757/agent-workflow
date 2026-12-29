"""Install, update and verify a project-scoped AI development workflow."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import posixpath
import re
import stat
import sys
import tempfile
import zipfile

BASE = Path(__file__).resolve().parent
LOCK = ".agents/workflow.lock.json"
ENTRY = "AGENTS.md"
START = b"<!-- agent-workflow:begin -->"
END = b"<!-- agent-workflow:end -->"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def version_key(version):
    require(isinstance(version, str) and re.fullmatch(r"\d+\.\d+\.\d+", version),
            "版本号应采用 x.y.z 格式")
    return tuple(map(int, version.split(".")))


def digest(data):
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def resources():
    """Read an identical payload from source or the portable zipapp."""
    if BASE.is_file():
        with zipfile.ZipFile(BASE) as archive:
            return {n: archive.read(n) for n in archive.namelist()
                    if n.startswith(("skills/", "project/")) or n in ("VERSION", "entry.md")}
    data = {n: (BASE / n).read_bytes() for n in ("VERSION", "entry.md")}
    for folder in ("skills", "project"):
        for file in (BASE / folder).rglob("*"):
            skill_asset = folder == "skills" and (file.parent.name, file.suffix) in {
                ("scripts", ".py"), ("scripts", ".mjs"),
                ("references", ".tsv"),
                ("assets", ".js"), ("assets", ".css"),
            }
            if file.is_file() and (skill_asset or file.suffix in (".md", ".yaml")):
                data[file.relative_to(BASE).as_posix()] = file.read_bytes()
    return data


def strip_fences(text):
    out, fence = [], None
    for line in text.splitlines():
        stripped = line.lstrip()
        if fence is None:
            match = re.match(r"(`{3,})[^`]*$|(~{3,}).*$", stripped)
            if match:
                fence = match.group(1) or match.group(2)
                continue
            out.append(line)
        elif stripped.startswith(fence[0] * len(fence)) and not stripped.strip(fence[0] + " \t"):
            fence = None
    return "\n".join(out)


def payload():
    data = resources().copy()
    version = data.pop("VERSION").decode().strip()
    version_key(version)
    entry = data.pop("entry.md").replace(b"\r\n", b"\n").strip()
    core = {ENTRY: START + b"\n" + entry + b"\n" + END}
    seeds = {}
    for rel, raw in data.items():
        raw = raw.replace(b"\r\n", b"\n")
        if rel.startswith("project/"):
            seeds[".agents/" + rel[8:]] = raw
        else:
            core[".agents/" + rel] = raw
    files = {**core, **seeds}
    require(".agents/skills/poteto-mode/SKILL.md" in core
            and ".agents/skills/dev-mode/SKILL.md" in core
            and ".agents/skills/teach/SKILL.md" in core
            and ".agents/workflow.yaml" in seeds,
            "工作流包缺少入口或配置")
    for rel, raw in files.items():
        text = raw.decode("utf-8")
        if not rel.endswith(".md"):
            continue
        if rel.endswith("/SKILL.md"):
            name = rel.split("/")[-2]
            require(re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name)
                    and text.startswith("---\nname: " + name + "\ndescription: ")
                    and "\n---\n" in text[4:], f"技能元数据错误: {rel}")
        for link in re.findall(r"\]\(([^)]+)\)", strip_fences(text)):
            if "://" not in link and not link.startswith("#"):
                dest = posixpath.normpath(posixpath.join(posixpath.dirname(rel), link.split("#")[0]))
                require(dest in files, f"无效引用: {rel} -> {link}")
    return version, core, seeds


def local(root, rel):
    """Keep writes inside the selected project, including on Windows junctions."""
    path = root
    for part in rel.split("/"):
        require(re.fullmatch(r"[a-zA-Z0-9._-]+", part) and part not in (".", "..")
                and not part.endswith("."), f"非法相对路径: {rel}")
        path = path / part
        try:
            info = path.lstat()
        except FileNotFoundError:
            continue
        require(not stat.S_ISLNK(info.st_mode)
                and not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT,
                f"拒绝经过符号链接或重解析点: {path}")
    return path


def read(path):
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None


def read_lock(raw):
    data = json.loads(raw)
    require(isinstance(data, dict) and data.get("schema") == 1, f"无法识别 {LOCK}")
    version_key(data.get("version"))
    files = data.get("files")
    require(isinstance(files, dict) and ENTRY in files, "安装清单缺少文件记录")
    for path, value in files.items():
        require((path == ENTRY or path.startswith((
                ".agents/skills/dev-", ".agents/skills/poteto-mode/", ".agents/skills/teach/",
        )))
                and isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value),
                f"安装清单异常: {path}")
    return data["version"], files


def merge_entry(original, desired):
    """Return the old managed block and replacement without decoding custom bytes."""
    raw = original or b""
    raw.decode("utf-8-sig")
    newline = b"\r\n" if b"\r\n" in raw else b"\n"
    block = desired.replace(b"\n", newline)
    if START not in raw and END not in raw:
        require(b"<!-- agent-workflow:" not in raw, "AGENTS.md 标记损坏")
        separator = b"" if not raw else (newline if raw.endswith(b"\n") else newline * 2)
        return None, raw + separator + block + newline
    require(raw.count(START) == raw.count(END) == 1 and raw.index(START) < raw.index(END),
            "AGENTS.md 管理标记缺失、重复或顺序错误")
    start, end = raw.index(START), raw.index(END) + len(END)
    return raw[start:end], raw[:start] + block + raw[end:]


def plan(root, action):
    version, core, seeds = payload()
    lock_path = local(root, LOCK)
    raw_lock = read(lock_path)
    if raw_lock is None:
        require(action == "init", "没有安装清单，请在目标项目根目录执行 init")
        previous, hashes = None, {}
    else:
        previous, hashes = read_lock(raw_lock)
        require(version_key(previous) <= version_key(version),
                f"项目版本 {previous} 高于当前工具 {version}，请使用更新的安装器")
    changes, conflicts = [], []
    for rel, source in core.items():
        path = local(root, rel)
        if rel.endswith("/SKILL.md"):
            flat = rel.removesuffix("/SKILL.md") + ".md"
            if local(root, flat).exists():
                conflicts.append(flat + "（存在同名的单文件技能）")
        raw = read(path)
        old, new = merge_entry(raw, source) if rel == ENTRY else (raw, source)
        if old is not None and digest(old) == digest(source):
            continue
        if old is not None and digest(old) != hashes.get(rel):
            conflicts.append(rel)
        else:
            changes.append((path, raw, new))
    # A removed upstream skill may be in use locally. Never delete from a lock file.
    for rel in sorted(set(hashes) - set(core)):
        if local(root, rel).exists():
            conflicts.append(rel + "（新版本已移除，请先检查并移出管理范围）")
    for rel, source in seeds.items():
        path = local(root, rel)
        if not path.exists():
            changes.append((path, None, source))
        else:
            require(path.is_file(), f"预期项目文件: {rel}")
    require(not conflicts, "以下通用文件或入口管理段存在冲突，未写入。请先保存并合并本地修改:\n"
            + "\n".join(conflicts))
    state = {"schema": 1, "version": version, "files": {p: digest(b) for p, b in core.items()}}
    if not raw_lock or json.loads(raw_lock) != state:
        changes.append((lock_path, raw_lock,
                        (json.dumps(state, indent=2, sort_keys=True) + "\n").encode()))
    if previous and action == "init" and changes:
        raise ValueError("项目已安装，请先 check，再使用 update 应用变更")
    return version, changes


def replace_file(path, before, after):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".workflow-")
    try:
        with os.fdopen(fd, "wb") as out:
            out.write(after)
        if before is not None:
            os.chmod(tmp, stat.S_IMODE(path.stat().st_mode))
        require(read(path) == before, f"执行期间文件已变化: {path}")
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)


def apply_changes(changes):
    done = []
    try:
        for path, old, new in changes:
            replace_file(path, old, new)
            done.append((path, old, new))
    except (OSError, ValueError, KeyboardInterrupt):
        for path, old, new in reversed(done):
            try:
                require(read(path) == new, f"文件已经改变: {path}")
                if old is None:
                    path.unlink()
                else:
                    replace_file(path, new, old)
            except (OSError, ValueError) as error:
                print(f"回滚失败，请检查 {path}: {error}", file=sys.stderr)
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("init", "check", "update"))
    parser.add_argument("project", nargs="?", default=".", help="已存在的项目根目录，默认为当前目录")
    parser.add_argument("--dry-run", action="store_true", help="只预览变更")
    parser.add_argument("--version", action="version", version=resources()["VERSION"].decode().strip())
    args = parser.parse_args(argv)
    root = Path(args.project).expanduser().resolve()
    require(root.is_dir(), f"请指定已存在的项目目录: {root}")
    require(root != Path(root.anchor) and root != Path.home().resolve(),
            "请指定项目目录，不能安装到磁盘根目录或用户主目录")
    if BASE.is_dir():
        require(root != BASE and BASE not in root.parents, "请将工作流装入独立项目，避免修改模板源")
    version, changes = plan(root, args.action)
    print(f"agent-workflow {version} | {root}")
    if not changes:
        print("OK  通用文件一致，项目配置与记录文件齐全。")
        return 0
    for path, old, _ in changes:
        print("+" if old is None else "~", path.relative_to(root))
    if args.action == "check":
        print(f"待同步 {len(changes)} 个文件。可使用 update --dry-run 预览。")
        return 1
    if args.dry_run:
        print("仅预览，未写入。")
    else:
        apply_changes(changes)
        print(f"已写入 {len(changes)} 个文件。请从项目根目录开始新会话。")
    return 0


def cli():
    if os.name == "nt" and not os.environ.get("PYTHONIOENCODING"):
        for stream in (sys.stdout, sys.stderr):
            if stream is not None and not stream.isatty():
                stream.reconfigure(encoding="utf-8")
    try:
        return main()
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as error:
        print(f"ERROR  {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(cli())
