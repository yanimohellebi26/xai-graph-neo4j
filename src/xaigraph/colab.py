"""Installation de Neo4j Community + Graph Data Science sans Docker (Google Colab, Linux).

    import xaigraph.colab as colab
    info = colab.install()          # télécharge, configure, charge le dump, démarre
    # -> {"uri": "bolt://127.0.0.1:7687", ...} ; l'authentification est désactivée (usage local)
"""
from __future__ import annotations

import os
import re
import shutil
import socket
import subprocess
import tarfile
import time
import urllib.request
from pathlib import Path

NEO4J_VERSION = "5.26.27"
GDS_VERSION = "2.13.10"
NEO4J_URL = f"https://dist.neo4j.org/neo4j-community-{NEO4J_VERSION}-unix.tar.gz"
GDS_URL = f"https://graphdatascience.ninja/neo4j-graph-data-science-{GDS_VERSION}.jar"
DUMP_URL = ("https://raw.githubusercontent.com/neo4j-graph-examples/recommendations/"
            "main/data/recommendations-5.26.dump")


def _run(cmd: str, env: dict | None = None, check: bool = True) -> str:
    res = subprocess.run(cmd, shell=True, capture_output=True, text=True, env=env)
    out = (res.stdout or "") + (res.stderr or "")
    if check and res.returncode != 0:
        raise RuntimeError(f"échec ({res.returncode}) : {cmd}\n{out[-3000:]}")
    return out


def _download(url: str, dest: Path, attempts: int = 4) -> Path:
    """Télécharge `url` vers `dest` ; nouvelle tentative si la connexion est coupée en route."""
    if not dest.exists() or dest.stat().st_size == 0:
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(dest.suffix + ".part")
        for attempt in range(attempts):
            try:
                urllib.request.urlretrieve(url, tmp)
                break
            except OSError:              # URLError, ContentTooShortError, connexion interrompue
                if attempt == attempts - 1:
                    raise
                time.sleep(5 * (attempt + 1))
        tmp.rename(dest)
    return dest


def _java_major(java: str) -> int:
    try:
        out = _run(f'"{java}" -version', check=False)
    except Exception:
        return 0
    match = re.search(r'version "(\d+)', out)
    return int(match.group(1)) if match else 0


def ensure_java() -> str:
    """Retourne un JAVA_HOME utilisable (Java 17 ou 21) ; l'installe avec apt si nécessaire."""
    candidates = sorted(Path("/usr/lib/jvm").glob("*")) if Path("/usr/lib/jvm").exists() else []
    for home in candidates:
        if _java_major(str(home / "bin" / "java")) in (17, 21):
            return str(home)
    _run("apt-get update -qq", check=False)
    for package in ("openjdk-21-jre-headless", "openjdk-17-jre-headless"):
        _run(f"DEBIAN_FRONTEND=noninteractive apt-get install -y -qq {package}", check=False)
        for home in sorted(Path("/usr/lib/jvm").glob("*")) if Path("/usr/lib/jvm").exists() else []:
            if _java_major(str(home / "bin" / "java")) in (17, 21):
                return str(home)
    raise RuntimeError("Java 17/21 introuvable après installation")


def _set_conf(conf: Path, settings: dict) -> None:
    """Écrit des réglages dans neo4j.conf sans jamais dupliquer une clé (validation stricte)."""
    lines = conf.read_text(encoding="utf-8").splitlines()
    keys = tuple(f"{k}=" for k in settings)
    lines = [ln for ln in lines if not ln.strip().startswith(keys)]
    lines += [f"{k}={v}" for k, v in settings.items()]
    conf.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _port_open(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(1.0)
        return s.connect_ex(("127.0.0.1", port)) == 0


def install(root: str = "/content", bolt_port: int = 7687, http_port: int = 7474,
            heap: str = "2g", pagecache: str = "1g", load_dump: bool = True,
            timeout: int = 240, verbose: bool = True) -> dict:
    """Installe et démarre Neo4j + GDS ; charge le jeu "Recommendations". Idempotent."""
    t0 = time.perf_counter()
    root_p = Path(root)
    home = root_p / f"neo4j-community-{NEO4J_VERSION}"
    java_home = ensure_java()
    env = {**os.environ, "JAVA_HOME": java_home, "NEO4J_HOME": str(home)}
    log = (lambda *a: print("[neo4j]", *a, flush=True)) if verbose else (lambda *a: None)
    log("Java :", java_home)

    if _port_open(bolt_port):
        log("déjà démarré sur le port", bolt_port)
        return _info(home, bolt_port, http_port, t0)

    if not (home / "bin" / "neo4j").exists():
        archive = _download(NEO4J_URL, root_p / "downloads" / f"neo4j-{NEO4J_VERSION}.tar.gz")
        with tarfile.open(archive) as tar:
            tar.extractall(root_p)
        log("Neo4j", NEO4J_VERSION, "extrait dans", home)
    jar = home / "plugins" / f"neo4j-graph-data-science-{GDS_VERSION}.jar"
    _download(GDS_URL, jar)
    log("GDS", GDS_VERSION, "installé")

    _set_conf(home / "conf" / "neo4j.conf", {
        "dbms.security.auth_enabled": "false",
        "dbms.security.procedures.unrestricted": "gds.*",
        "server.default_listen_address": "127.0.0.1",
        "server.bolt.listen_address": f":{bolt_port}",
        "server.http.listen_address": f":{http_port}",
        "server.memory.heap.initial_size": "1g",
        "server.memory.heap.max_size": heap,
        "server.memory.pagecache.size": pagecache,
        "dbms.usage_report.enabled": "false",
    })

    marker = home / "data" / ".dump_loaded"
    if load_dump and not marker.exists():
        dump_dir = root_p / "dumps"
        _download(DUMP_URL, dump_dir / "neo4j.dump")
        _run(f'"{home}/bin/neo4j-admin" database load neo4j --from-path="{dump_dir}" '
             f"--overwrite-destination=true", env=env)
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text("ok")
        log("dump Recommendations chargé")

    _run(f'"{home}/bin/neo4j" start', env=env)
    deadline = time.time() + timeout
    while time.time() < deadline and not _port_open(bolt_port):
        time.sleep(2)
    if not _port_open(bolt_port):
        tail = _run(f'tail -n 40 "{home}/logs/neo4j.log"', check=False)
        raise RuntimeError(f"Neo4j n'a pas démarré en {timeout} s :\n{tail}")
    time.sleep(3)
    log(f"démarré en {time.perf_counter() - t0:.0f} s")
    return _info(home, bolt_port, http_port, t0)


def _info(home: Path, bolt_port: int, http_port: int, t0: float) -> dict:
    uri = f"bolt://127.0.0.1:{bolt_port}"
    os.environ["NEO4J_URI"] = uri
    os.environ["NEO4J_USER"] = "neo4j"
    os.environ["NEO4J_PASSWORD"] = ""
    os.environ["NEO4J_DATABASE"] = "neo4j"
    return {"uri": uri, "home": str(home), "http": f"http://127.0.0.1:{http_port}",
            "seconds": round(time.perf_counter() - t0, 1)}


def stop(root: str = "/content") -> None:
    home = Path(root) / f"neo4j-community-{NEO4J_VERSION}"
    if (home / "bin" / "neo4j").exists():
        _run(f'"{home}/bin/neo4j" stop', env={**os.environ, "JAVA_HOME": ensure_java()}, check=False)


def available() -> bool:
    """Vrai sur une machine où cette installation a un sens (Linux avec apt ou Java présent)."""
    return os.name == "posix" and (shutil.which("apt-get") is not None or shutil.which("java") is not None)
