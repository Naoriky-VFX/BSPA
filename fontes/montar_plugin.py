# Monta a pasta do plugin (plugin/bspa/kit) com só o que faz o plugin funcionar.
# Uso (na raiz do repositório): python fontes/montar_plugin.py
# Rode sempre que mudar algo em kit/. Fica de fora: Seletor (página grande), cache do Python.
# Builds plugin/bspa/kit with only what the plugin needs. Run it after any change in kit/.
import shutil
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ORIGEM, DESTINO = RAIZ / "kit", RAIZ / "plugin" / "bspa" / "kit"
FORA = {"Seletor_BSPA_5_0.html", "__pycache__"}

if DESTINO.exists():
    shutil.rmtree(DESTINO)
DESTINO.mkdir(parents=True)
n = 0
for item in sorted(ORIGEM.iterdir()):
    if item.name in FORA:
        continue
    if item.is_dir():
        shutil.copytree(item, DESTINO / item.name, ignore=shutil.ignore_patterns("__pycache__"))
        n += sum(1 for x in (DESTINO / item.name).rglob("*") if x.is_file())
    else:
        shutil.copy2(item, DESTINO / item.name)
        n += 1
shutil.copy2(RAIZ / "LICENSE", RAIZ / "plugin" / "bspa" / "LICENSE")
print(f"ok: {n} arquivos em {DESTINO.relative_to(RAIZ)} + LICENSE")
