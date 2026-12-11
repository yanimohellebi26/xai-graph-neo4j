# Machine Linux jetable qui exécute les notebooks Colab hors de Colab (tools/execute_notebook.py).
# Le notebook installe lui-même Neo4j Community + GDS dans /content, comme sur Colab ; Java 17
# est préinstallé pour qu'il n'ait pas besoin d'apt-get ; zip sert à la dernière cellule (archive des
# résultats, comme sur Colab). Utilisation : voir docker-compose.yml.
FROM python:3.12-slim-bookworm

RUN mkdir -p /usr/share/man/man1 \
 && apt-get update \
 && apt-get install -y --no-install-recommends openjdk-17-jre-headless procps zip \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /projet
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# /content joue le rôle du disque de Colab ; HOME y pointe pour Jupyter et matplotlib.
RUN mkdir -p /content && chmod 777 /content
ENV HOME=/content
