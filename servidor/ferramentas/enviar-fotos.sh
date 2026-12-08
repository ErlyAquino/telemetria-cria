#!/usr/bin/env bash
# Envia para o GitHub (ramo main) as fotos novas de servidor/imagens/.
#
# DESLIGADO em 08/12/2026: as fotos saíram do main e ficam só no disco do servidor,
# para o download do projeto ser pequeno. O timer foi desativado no servidor
# (systemctl --user disable --now telemetria-fotos.timer). Não o reative sem decisão
# da coordenação: cada envio volta a pôr as fotos no GitHub.
#
# Não mexe na pasta de trabalho nem no ramo em que o repositório está: monta o
# commit num índice temporário, em cima do main do GitHub, e envia só ele.
# Foto apagada do disco continua no GitHub (o script só acrescenta).
#
# Para poupar espaço no GitHub, só vão as fotos das pastas de dia a partir de
# FOTOS_DESDE. As mais antigas continuam no disco do servidor e não são enviadas
# (as de antes de 02/12/2026 foram retiradas do main em 04/12/2026).
#
# Uso manual:      bash servidor/ferramentas/enviar-fotos.sh
# A cada 5 horas:  ver servidor/ferramentas/systemd/telemetria-fotos.timer
set -euo pipefail

RAIZ="$(git -C "$(dirname "$(readlink -f "$0")")" rev-parse --show-toplevel)"
cd "$RAIZ"
PASTA="servidor/imagens"
FOTOS_DESDE="${FOTOS_DESDE:-2026-12-02}"   # pasta de dia (AAAA-MM-DD) mais antiga que vai ao GitHub
[ -d "$PASTA" ] || { echo "Sem a pasta $PASTA: nada a enviar."; exit 0; }

git fetch --quiet origin main
BASE="$(git rev-parse origin/main)"

export GIT_INDEX_FILE="$(mktemp)"
trap 'rm -f "$GIT_INDEX_FILE"' EXIT
git read-tree "$BASE"
# Só fotos fechadas há mais de 1 minuto: a que o servidor está gravando fica para a próxima.
# As fotos ficam em $PASTA/projeto/no/AAAA-MM-DD/hh-mm-ss.jpg: o dia é o nome da pasta.
find "$PASTA" -type f -name '*.jpg' -mmin +1 -print0 |
  while IFS= read -r -d '' foto; do
    pasta_do_dia="${foto%/*}"
    dia="${pasta_do_dia##*/}"
    if [[ "$dia" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ && "$dia" < "$FOTOS_DESDE" ]]; then continue; fi
    printf '%s\0' "$foto"
  done | git update-index --add -z --stdin

NOVAS="$(git diff-index --cached --name-only "$BASE" -- "$PASTA" | wc -l)"
if [ "$NOVAS" -eq 0 ]; then
  echo "$(date '+%F %T')  nenhuma foto nova."
  exit 0
fi

ARVORE="$(git write-tree)"
COMMIT="$(git commit-tree "$ARVORE" -p "$BASE" \
  -m "Fotos da horta: $NOVAS arquivo(s) até $(date '+%Y-%m-%d %H:%M')")"
git push --quiet origin "$COMMIT:refs/heads/main"
echo "$(date '+%F %T')  $NOVAS foto(s) enviada(s) no commit ${COMMIT:0:7}."
