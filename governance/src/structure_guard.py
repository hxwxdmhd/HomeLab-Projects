#!/usr/bin/env python3
"""HLS file/folder guard. Python standard library, local filesystem only.

All mutating subcommands are dry-run without --apply. Never moves/deletes data.
"""
from __future__ import annotations
import argparse
from datetime import date, datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

REPO = Path(__file__).resolve().parent.parent
RULES = json.loads((REPO / 'policy' / 'rules.json').read_text(encoding='utf-8'))
ALLOWED_FOLDERS = set(RULES['allow_directories'])
SIDECAR_EXT = set(RULES['sidecar_extensions'])
FORBIDDEN = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
RESERVED = re.compile(r'^(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?$', re.I)
NAME_RE = re.compile(RULES['folder_naming_regex'])
DATE = date.today().isoformat()


def project_slug(value: str) -> str:
    if not re.fullmatch(r'[a-z][a-z0-9_-]{2,80}', value):
        raise ValueError('project-id must be lower-case ASCII a-z/0-9/_/- and >=3 characters')
    return value


def valid_component(name: str) -> bool:
    return bool(name) and name not in {'.','..'} and not name.endswith((' ','.')) and not FORBIDDEN.search(name) and not RESERVED.match(name) and len(name) <= 100


def safe_relative(root: Path, relative: str) -> Path:
    candidate = Path(relative)
    if candidate.is_absolute() or ':' in relative or relative.startswith(('\\','/')):
        raise ValueError('Absolute and drive paths are not allowed; provide a path relative to --root')
    if not candidate.parts or any(not valid_component(part) for part in candidate.parts):
        raise ValueError('Invalid/unsafe path component')
    resolved = (root / candidate).resolve()
    if not resolved.is_relative_to(root.resolve()):
        raise ValueError('Symlink or traversal leaves the governed root')
    if len(str(resolved)) > 240:
        raise ValueError('Portable Windows path budget exceeded (240 chars)')
    return resolved


def frontmatter(kind: str, pid: str, folder: str, privacy: str, origin: str = 'local') -> str:
    return (f'---\nid: {kind}:{pid}:{folder}\ntype: {kind}\nproject_id: {pid}\n'
            f'parent: {origin}\nowner: unknown\ncreated_by: unknown\nagent_id: none\n'
            f'tool: structure_guard.py\nsource_ref: {origin}\ncreated: {DATE}\nupdated: {DATE}\n'
            f'privacy: {privacy}\nstatus: ACTIVE\ntags: [type/{kind}, source/local]\n---\n')


def folder_readme(pid: str, relative: str, privacy: str) -> str:
    title = relative.split('/')[-1] if relative else pid
    return frontmatter('folder', pid, title, privacy, relative or '.') + (
        f'# {title}\n\n## Zweck\nProjektbezogene Ablage für `{pid}`. Funktion: {relative or 'Project root'}.\n\n'
        '## Regeln\nVor Schreibzugriff AGENTS.md und PROJECT.md des Projektstamms prüfen. '\
        'Dateityp, Ursprung und Ziel hier dokumentieren; Binärdaten benötigen `<filename>.meta.md`.\n\n'
        '## Zugehörigkeit / Links\n- [[PROJECT]]\n- [[INDEX]] (falls vorhanden)\n\n'
        '## Nachweise\nCreator bleibt `unknown`, solange keine beweiskräftigen Metadaten vorliegen.\n')


def header_ok(path: Path) -> bool:
    try:
        text = path.read_text(encoding='utf-8-sig')[:16000]
    except (OSError,UnicodeError):
        return False
    if not text.startswith('---\n'):
        return False
    close = text.find('\n---\n', 4)
    if close < 0:
        return False
    section = text[:close]
    return all(re.search(r'(?m)^'+key+r':\s*\S+', section) for key in ('id','type','project_id','created','privacy'))


def marker(root: Path) -> bool:
    return all((root / f).is_file() for f in ('README.md','PROJECT.md','AGENTS.md'))


def is_skipped(relative: Path) -> bool:
    return any(p in ALLOWED_FOLDERS or p.startswith('.') and p not in {'.github'} for p in relative.parts)


def ignored_file(path: Path) -> bool:
    return path.name in RULES['exclude_files'] or path.name.endswith('.meta.md')


def diagnostics(root: Path, changed_paths: list[str] | None = None) -> list[dict]:
    problems = []
    def issue(level: str, path: Path, code: str, detail: str):
        problems.append({'severity':level,'path':str(path),'rule':code,'message':detail})
    if not root.is_dir():
        return [{'severity':'ERROR','path':str(root),'rule':'NO_ROOT','message':'Directory missing'}]
    if not marker(root):
        issue('ERROR',root,'PROJECT_MARKER','Root needs README.md, PROJECT.md, AGENTS.md')
    elif not header_ok(root / 'README.md'):
        issue('ERROR',root / 'README.md','FRONTMATTER','Root README.md needs YAML metadata')
    paths: list[Path] = []
    if changed_paths is not None:
        for rel in changed_paths:
            try:
                path = safe_relative(root,rel)
            except ValueError as e:
                issue('ERROR',root,'UNSAFE_PATH',str(e)); continue
            if path.exists():
                paths.append(path)
                paths.append(path.parent)
    else:
        for base, dirs, files in os.walk(root):
            parent = Path(base)
            dirs[:] = [x for x in dirs if not is_skipped((parent / x).relative_to(root))]
            paths.extend([parent] + [parent / x for x in files])
    checked = set()
    for path in paths:
        if path in checked or path == root or is_skipped(path.relative_to(root)):
            continue
        checked.add(path)
        rel = path.relative_to(root)
        if path.is_dir():
            if not (path / 'README.md').is_file():
                issue('ERROR',path,'FOLDER_README','Missing README.md')
            elif not header_ok(path / 'README.md'):
                issue('ERROR',path / 'README.md','FRONTMATTER','Missing metadata frontmatter')
            # Legacy weird names are warnings outside strictly new paths; no rename implied.
            if not NAME_RE.fullmatch(path.name):
                issue('WARN',path,'LEGACY_NAME','Noncanonical folder label; preserve until reviewed')
        elif path.is_file():
            if path.name == 'README.md' and not header_ok(path):
                issue('ERROR',path,'FRONTMATTER','README.md needs YAML metadata')
            if path.suffix.lower() in SIDECAR_EXT and not (path.parent / (path.name+'.meta.md')).is_file():
                issue('ERROR',path,'SIDECAR','Binary/export needs companion .meta.md')
            if path.suffix.lower() in SIDECAR_EXT and (path.parent / (path.name+'.meta.md')).is_file() and not header_ok(path.parent / (path.name+'.meta.md')):
                issue('ERROR',path,'SIDECAR_FRONTMATTER','File sidecar needs metadata frontmatter')
            if path.name.lower().startswith(('untitled','new document','final_final')):
                issue('WARN',path,'GENERIC_NAME','Ambiguous file title')
    return sorted(problems, key=lambda x:(x['severity'],x['path'],x['rule']))


def mkdir(root:Path, relative:str, pid:str, privacy:str, apply:bool) -> dict:
    target=safe_relative(root,relative)
    if target.exists():
        return {'status':'EXISTS_NO_CHANGE','path':str(target),'note':'No legacy rewriting'}
    if not marker(root):
        raise ValueError('Project markers missing: run bootstrap --apply first')
    chain=[]; p=target
    while p!=root and not p.exists():
        if not NAME_RE.fullmatch(p.name): raise ValueError(f'Noncanonical new folder: {p.name}')
        chain.append(p);p=p.parent
    if p!=root and not (p / 'README.md').is_file():
        raise ValueError(f'Existing parent lacks README.md: {p}; review before extending')
    operations=[{'mkdir':str(p),'readme':str(p/'README.md')} for p in reversed(chain)]
    if apply:
        for path in reversed(chain):
            path.mkdir(exist_ok=False)
            (path/'README.md').write_text(folder_readme(pid,str(path.relative_to(root)).replace(os.sep,'/'),privacy),encoding='utf-8')
    return {'status':'APPLIED' if apply else 'DRY_RUN','operations':operations}


def bootstrap(root:Path, pid:str, privacy:str, apply:bool) -> dict:
    existing=[f for f in ('README.md','PROJECT.md','AGENTS.md') if (root/f).exists()]
    missing=[f for f in ('README.md','PROJECT.md','AGENTS.md') if f not in existing]
    if not root.exists(): parent=root.parent
    elif root.is_dir(): parent=root
    else: raise ValueError('Target root is not a directory')
    result={'status':'APPLIED' if apply else 'DRY_RUN', 'root':str(root),'existing_untouched':existing,'would_create':missing}
    if apply:
        root.mkdir(parents=True,exist_ok=True)
        if 'README.md' in missing:
            (root/'README.md').write_text(folder_readme(pid,'',privacy),encoding='utf-8')
        if 'PROJECT.md' in missing:
            (root/'PROJECT.md').write_text(frontmatter('project',pid,pid,privacy)+
                f'# Project {pid}\n\nCanonical local root: `{root}`\n\n## Goal\nTo document.\n\n## Sources, state and permissions\nUnknown pending operator inventory.\n',encoding='utf-8')
        if 'AGENTS.md' in missing:
            (root/'AGENTS.md').write_text(
                '# Agent write safety - HLS\n\nBefore file/folder writes, read README.md and PROJECT.md, '\
                'run `structure_guard.py` from the governance suite, and preserve existing files. '\
                'New folders require README.md with frontmatter, and binary exports require .meta.md. '\
                'No cloud moves, deletes or sharing without approval.\n',encoding='utf-8')
    return result


def sha256(path:Path)->str:
    h=hashlib.sha256()
    with path.open('rb') as inp:
        for chunk in iter(lambda:inp.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()


def copy_artifact(root:Path,relative:str,pid:str,src:Path,privacy:str,apply:bool) -> dict:
    target=safe_relative(root,relative)
    if not src.is_file():raise ValueError('Input artifact missing')
    if target.exists():raise ValueError('Target exists, refusing overwrite')
    if not marker(root):raise ValueError('Missing project markers')
    if not target.parent.is_dir() or not (target.parent/'README.md').is_file():
        raise ValueError('Parent must exist with README.md; use mkdir first')
    sidecar_needed=target.suffix.lower() in SIDECAR_EXT
    sidecar=target.parent/(target.name+'.meta.md')
    if sidecar_needed and sidecar.exists():raise ValueError('Target sidecar already exists')
    preview={'status':'APPLIED' if apply else 'DRY_RUN','from':str(src),'to':str(target),'sha256':sha256(src),'sidecar':str(sidecar) if sidecar_needed else None}
    if apply:
        shutil.copy2(src,target)
        if sidecar_needed:
            body=frontmatter('artifact',pid,target.stem,privacy,str(src)).replace('status: ACTIVE','status: REVIEW')
            sidecar.write_text(body+f'# Artifact: {target.name}\n\nSHA256: `{preview["sha256"]}`\n\nOriginal retained: `{src}`\n\nLicense/permissions: not verified\n',encoding='utf-8')
    return preview


def scan(root:Path)->dict:
    result={'root':str(root),'utc':datetime.now(timezone.utc).isoformat(),'files':0,'folders':0,'bytes':0,'issues':[]}
    for base,dirs,files in os.walk(root):
        parent=Path(base)
        dirs[:]=[d for d in dirs if not is_skipped((parent/d).relative_to(root))]
        result['folders']+=len(dirs)
        result['files']+=len(files)
        for f in files:
            try:result['bytes']+=(parent/f).stat().st_size
            except OSError:pass
    result['issues']=diagnostics(root)
    return result


def main(argv=None)->int:
    p=argparse.ArgumentParser(description='HLS governance. No mutation unless --apply; no delete/move functionality.')
    p.add_argument('command',choices=['bootstrap','mkdir','copy-file','validate','scan'])
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--project-id',default='hls_project')
    p.add_argument('--privacy',choices=RULES['privacy_classes'],default='INTERNAL')
    p.add_argument('--relative',help='Target relative path under root')
    p.add_argument('--from-file',type=Path)
    p.add_argument('--changed-path',action='append',default=None,help='Run checks only for new relative paths and their parents')
    p.add_argument('--staged',action='store_true',help='Check only git-staged newly added paths (NUL-safe)')
    p.add_argument('--strict',action='store_true',help='Return nonzero for rule violations')
    p.add_argument('--output',type=Path,help='Save machine-readable results when explicitly requested')
    p.add_argument('--apply',action='store_true')
    args=p.parse_args(argv)
    root=args.root.expanduser().resolve()
    pid=project_slug(args.project_id)
    if args.command=='bootstrap': result=bootstrap(root,pid,args.privacy,args.apply)
    elif args.command=='mkdir':
        if not args.relative:raise ValueError('--relative required')
        result=mkdir(root,args.relative,pid,args.privacy,args.apply)
    elif args.command=='copy-file':
        if not args.relative or not args.from_file:raise ValueError('--relative and --from-file required')
        result=copy_artifact(root,args.relative,pid,args.from_file,args.privacy,args.apply)
    elif args.command=='validate':
        changed=args.changed_path
        if args.staged:
            cp=subprocess.run(['git','-C',str(root),'diff','--cached','--name-only','--diff-filter=A','-z'],capture_output=True,check=True)
            changed=[item.decode('utf-8','replace') for item in cp.stdout.split(b'\0') if item]
        result={'root':str(root),'issues':diagnostics(root,changed),'strict':args.strict,'changed_paths_checked':changed}
    else:result=scan(root)
    print(json.dumps(result,indent=2,ensure_ascii=False))
    if args.output:
        if not args.apply:raise ValueError('--output requires --apply (for the report file only)')
        args.output.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
    if args.command=='validate' and args.strict and any(x['severity']=='ERROR' for x in result['issues']):return 2
    return 0

if __name__=='__main__':
    try:raise SystemExit(main())
    except (OSError,ValueError) as exc:
        print('ERROR:',exc,file=sys.stderr);raise SystemExit(2)
