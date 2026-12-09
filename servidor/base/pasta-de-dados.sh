#!/usr/bin/env bash
# Mantém o banco da telemetria (InfluxDB) no disco em que o projeto foi instalado.
#
# O pacote do InfluxDB guarda o banco em /var/lib/influxdb, no disco do sistema.
# Quando o projeto está em outro disco (um disco de dados, por exemplo), o banco
# cresce no disco errado e disputa espaço com o sistema e com a pasta pessoal.
# Foi o que parou a gravação em 09/12/2026: veja
# decisoes/2026-12-09-banco-no-disco-do-projeto.md.
#
# O instalar.sh carrega este arquivo e chama colocar_banco_no_disco_do_projeto.
# Para só mover o banco de uma instalação que já existe, sem reinstalar nada:
#   sudo bash CAMINHO_DO_PROJETO/servidor/base/pasta-de-dados.sh
# Para escolher a pasta (o banco fica em PASTA/influxdb):
#   sudo bash CAMINHO_DO_PROJETO/servidor/base/pasta-de-dados.sh --dados PASTA

INFLUX_CONFIG="${INFLUX_CONFIG:-/etc/influxdb/config.toml}"
INFLUX_DADOS_PADRAO="${INFLUX_DADOS_PADRAO:-/var/lib/influxdb}"
INFLUX_USUARIO="${INFLUX_USUARIO:-influxdb}"
INFLUX_ENDERECO="${INFLUX_ENDERECO:-http://localhost:8086}"
NOME_DA_PASTA_DE_DADOS=telemetria-cria-dados
# O que forma o banco, dentro da pasta dele.
PARTES_DO_BANCO=(influxd.bolt influxd.sqlite engine)
# Folga exigida no destino além do tamanho do banco, em MB.
FOLGA_PARA_MOVER_MB=1024

declare -F aviso > /dev/null || aviso() { printf '    %s\n' "$1"; }

# As três funções abaixo conversam com o sistema. Ficam separadas para o teste
# (que roda um InfluxDB à parte, sem ser root) poder trocá-las.
parar_influxdb() { systemctl stop influxdb; }
iniciar_influxdb() { systemctl start influxdb; }
usuario_do_banco_entra() { runuser -u "$INFLUX_USUARIO" -- test -x "$1"; }

# Faz uma cópia do banco com ele ligado. Além de ser uma cópia de segurança, o
# pedido de backup obriga o InfluxDB a passar para os arquivos definitivos tudo
# o que ainda está só no arquivo de espera (WAL). Isso precisa acontecer antes
# de qualquer parada: se o WAL tiver um trecho estragado (um disco cheio deixa
# isso), o InfluxDB joga fora, ao religar, tudo o que foi gravado depois do
# estrago. Foi assim que as leituras de 13h31 a 15h57 de 09/12/2026 se perderam.
copiar_banco_ligado() {
  local saida
  saida="$(influx backup "$1" 2>&1)" && return 0
  printf '%s\n' "$saida" | tail -3 | sed 's/^/    /'
  return 1
}

# Faz o InfluxDB esperar o disco do banco estar montado antes de subir. Sem
# isso, se o disco de dados demorar ou faltar na partida do computador, o
# InfluxDB criaria um banco novo e vazio na pasta desmontada, no disco do sistema.
AMARRA_DO_INFLUX=/etc/systemd/system/influxdb.service.d/telemetria-dados.conf
amarrar_influxdb_ao_disco() {
  install -d -m 755 "$(dirname "$AMARRA_DO_INFLUX")"
  printf '# Criado por servidor/base/pasta-de-dados.sh (telemetria-cria).\n[Unit]\nRequiresMountsFor=%s\n' "$1" > "$AMARRA_DO_INFLUX"
  systemctl daemon-reload
}
desamarrar_influxdb_do_disco() {
  rm -f "$AMARRA_DO_INFLUX"
  systemctl daemon-reload
}

# A pasta que já existe mais próxima do caminho dado (ele mesmo, se existir).
pasta_existente() {
  local caminho="$1"
  while [[ ! -d "$caminho" ]]; do caminho="$(dirname "$caminho")"; done
  printf '%s\n' "$caminho"
}

# Partição onde um caminho fica, como /dev/sda2. No btrfs, o findmnt acrescenta
# o subvolume entre colchetes: ele sai, porque subvolumes dividem o mesmo espaço.
particao_de() { findmnt -n -o SOURCE -T "$(pasta_existente "$1")" | sed 's/\[.*//'; }
ponto_de_montagem_de() { findmnt -n -o TARGET -T "$(pasta_existente "$1")"; }
tipo_de_disco_de() { findmnt -n -o FSTYPE -T "$(pasta_existente "$1")"; }
livre_mb_em() { echo $(($(df --output=avail -k "$(pasta_existente "$1")" | tail -1) / 1024)); }

# Pasta onde o InfluxDB guarda o banco hoje, pelo arquivo de configuração.
pasta_atual_do_banco() {
  local motor=""
  [[ -f "$INFLUX_CONFIG" ]] \
    && motor="$(sed -n 's/^[[:space:]]*engine-path[[:space:]]*=[[:space:]]*"\(.*\)"[[:space:]]*$/\1/p' "$INFLUX_CONFIG" | tail -1)"
  if [[ -n "$motor" ]]; then dirname "$motor"; else printf '%s\n' "$INFLUX_DADOS_PADRAO"; fi
}

# O banco já foi configurado (organização, bucket e usuário criados)?
# Responde sim, nao ou sem-resposta.
banco_configurado() {
  local resposta
  resposta="$(curl -s -m 5 "$INFLUX_ENDERECO/api/v2/setup" 2> /dev/null)" || true
  if grep -q '"allowed": *false' <<< "$resposta"; then
    echo sim
  elif grep -q '"allowed": *true' <<< "$resposta"; then
    echo nao
  else
    echo sem-resposta
  fi
}

esperar_influxdb() {
  local segundos="${1:-60}" _
  for _ in $(seq "$segundos"); do
    curl -sf -m 3 "$INFLUX_ENDERECO/health" > /dev/null && return 0
    sleep 1
  done
  return 1
}

# Grava no arquivo de configuração os três caminhos do banco, mantendo o resto.
# Os caminhos vão no começo: no TOML, o que vem depois de uma [seção] pertence a ela.
# O arquivo novo é escrito ao lado e só então troca de nome: se faltar espaço no
# disco do sistema no meio da escrita, o arquivo que vale continua inteiro.
gravar_caminhos_do_influx() {
  local pasta="$1" novo="$INFLUX_CONFIG.novo"
  install -d -m 755 "$(dirname "$INFLUX_CONFIG")" || return 1
  {
    printf 'bolt-path = "%s/influxd.bolt"\n' "$pasta"
    printf 'engine-path = "%s/engine"\n' "$pasta"
    printf 'sqlite-path = "%s/influxd.sqlite"\n' "$pasta"
    if [[ -f "$INFLUX_CONFIG" ]]; then
      grep -v -E '^[[:space:]]*(bolt-path|engine-path|sqlite-path)[[:space:]]*=' "$INFLUX_CONFIG" || true
    fi
  } > "$novo" && chmod 644 "$novo" && mv -f -- "$novo" "$INFLUX_CONFIG" && return 0
  rm -f -- "$novo"
  return 1
}

# Lista "caminho tamanho" de todos os arquivos do banco numa pasta, para comparar
# a cópia com o original.
inventario_do_banco() {
  local pasta="$1" parte
  for parte in "${PARTES_DO_BANCO[@]}"; do
    [[ -e "$pasta/$parte" ]] && (cd "$pasta" && find "$parte" -type f -printf '%p %s\n')
  done | sort
}

# Escolhe onde o banco deve ficar e deixa a resposta em $PASTA_DO_BANCO.
#   $1  pasta do projeto
#   $2  pasta pedida com --dados (opcional)
# Sem pedido: se o banco já está na partição do projeto, fica onde está. Senão,
# vai para "telemetria-cria-dados", ao lado da pasta do projeto; se o usuário do
# banco não consegue chegar lá (a pasta pessoal não deixa outros usuários
# entrarem), vai para a raiz do disco do projeto.
escolher_pasta_do_banco() {
  local raiz="$1" pedida="${2:-}" atual vizinha
  atual="$(pasta_atual_do_banco)"
  if [[ -n "$pedida" ]]; then
    PASTA_DO_BANCO="$pedida/influxdb"
  elif [[ "$(particao_de "$atual")" == "$(particao_de "$raiz")" ]]; then
    PASTA_DO_BANCO="$atual"
  else
    vizinha="$(dirname "$raiz")"
    if usuario_do_banco_entra "$vizinha"; then
      PASTA_DO_BANCO="$vizinha/$NOME_DA_PASTA_DE_DADOS/influxdb"
    else
      PASTA_DO_BANCO="$(ponto_de_montagem_de "$raiz")/$NOME_DA_PASTA_DE_DADOS/influxdb"
    fi
  fi
  # Sem barras repetidas nem barra no fim.
  PASTA_DO_BANCO="$(sed -E 's|/+|/|g; s|(.)/$|\1|' <<< "$PASTA_DO_BANCO")"
}

# O destino serve para o banco? Devolve 1, com a explicação, se não servir.
conferir_destino_do_banco() {
  local destino="$1" tipo
  if [[ "$destino" != /* || "$destino" =~ [[:space:]\"\'\\%] ]]; then
    aviso "A pasta de dados precisa de um caminho completo, começando com /, sem espaços, aspas, % nem barra invertida: $destino"
    return 1
  fi
  tipo="$(tipo_de_disco_de "$destino")"
  case "$tipo" in
    vfat | exfat | ntfs | ntfs3 | fuseblk | msdos)
      aviso "O disco de $destino é do tipo $tipo (do Windows) e não guarda o dono dos arquivos: o InfluxDB não funciona nele."
      return 1
      ;;
  esac
  if ! usuario_do_banco_entra "$(pasta_existente "$destino")"; then
    aviso "O usuário $INFLUX_USUARIO não consegue entrar em $(pasta_existente "$destino"): alguma pasta do caminho só deixa o dono passar."
    return 1
  fi
}

# Desfaz uma mudança que não deu certo: o InfluxDB volta a usar a pasta antiga.
# A cópia incompleta ou recusada é apagada; o original não foi tocado.
desfazer_mudanca_do_banco() {
  local destino="$1" config_antiga="$2" parte
  parar_influxdb || true
  # Trocar de nome não precisa de espaço livre: funciona até com o disco cheio.
  if [[ -n "$config_antiga" ]]; then
    mv -f -- "$config_antiga" "$INFLUX_CONFIG"
  fi
  # A espera pelo disco volta a valer para a pasta antiga; na pasta do pacote,
  # que fica no disco do sistema, ela não é necessária.
  if [[ "$(pasta_atual_do_banco)" == "$INFLUX_DADOS_PADRAO" ]]; then
    desamarrar_influxdb_do_disco || true
  else
    amarrar_influxdb_ao_disco "$(pasta_atual_do_banco)" || true
  fi
  for parte in "${PARTES_DO_BANCO[@]}"; do rm -rf -- "${destino:?}/$parte"; done
  rmdir --ignore-fail-on-non-empty "$destino" "$(dirname "$destino")" 2> /dev/null || true
  iniciar_influxdb || true
  aviso "Nada mudou: o banco continua em $(pasta_atual_do_banco)."
}

# Move o banco para $2 e confere. O original só é apagado depois que o InfluxDB
# abre a cópia e reconhece a configuração que já existia.
mover_banco() {
  local origem="$1" destino="$2" parte antes depois config_antiga="" tinha_leituras=nao
  local precisa_mb livre_mb iguais copia existentes=()

  for parte in "${PARTES_DO_BANCO[@]}"; do
    [[ -e "$origem/$parte" ]] && existentes+=("$parte")
    if [[ -e "$destino/$parte" ]]; then
      aviso "Já existe um banco em $destino ($parte). Nada foi movido: escolha outra pasta com --dados ou tire esse de lá."
      return 1
    fi
  done
  [[ -n "$(find "$origem/engine/data" -mindepth 1 -maxdepth 1 -print -quit 2> /dev/null)" ]] && tinha_leituras=sim

  if ((${#existentes[@]} > 0)); then
    precisa_mb=$(($(cd "$origem" && du -sk --total "${existentes[@]}" | tail -1 | cut -f1) / 1024))
    livre_mb="$(livre_mb_em "$destino")"
    if ((livre_mb < precisa_mb + FOLGA_PARA_MOVER_MB)); then
      aviso "Falta espaço em $(ponto_de_montagem_de "$destino"): o banco tem $precisa_mb MB e há $livre_mb MB livres (é preciso sobrar $FOLGA_PARA_MOVER_MB MB)."
      return 1
    fi
  fi

  antes="$(banco_configurado)"
  if ! install -d -m 755 "$(dirname "$destino")"; then
    aviso "Não foi possível criar $(dirname "$destino")."
    return 1
  fi
  # Com o banco no ar e com leituras, nada para antes de uma cópia: veja
  # copiar_banco_ligado. Com o banco fora do ar não há o que consolidar.
  if [[ "$antes" == sim ]]; then
    copia="$(dirname "$destino")/backup-antes-de-mover-$(date +%Y%m%d-%H%M%S)"
    aviso "Copiando o banco, ainda ligado, para $copia..."
    if ! copiar_banco_ligado "$copia"; then
      rm -rf -- "$copia"
      aviso "A cópia de segurança falhou, e por isso o banco não foi parado nem movido."
      aviso "Ela usa o token de administrador, em /root/.influxdbv2/configs: confira com 'sudo influx bucket list'."
      return 1
    fi
  elif [[ "$antes" == sem-resposta && "$tinha_leituras" == sim ]]; then
    aviso "Atenção: o InfluxDB não está respondendo, então não foi possível copiar o banco antes de mover."
  fi
  aviso "Movendo o banco de $origem para $destino..."
  parar_influxdb || { aviso "Não foi possível parar o InfluxDB."; return 1; }
  if ! install -d -m 750 -o "$INFLUX_USUARIO" -g "$INFLUX_USUARIO" "$destino"; then
    aviso "Não foi possível criar $destino."
    iniciar_influxdb || true
    return 1
  fi

  if ((${#existentes[@]} > 0)); then
    if ! (cd "$origem" && cp -a -- "${existentes[@]}" "$destino/"); then
      aviso "A cópia falhou."
      desfazer_mudanca_do_banco "$destino" ""
      return 1
    fi
    # Mesmos arquivos, com os mesmos tamanhos e o mesmo conteúdo.
    iguais=sim
    [[ "$(inventario_do_banco "$origem")" == "$(inventario_do_banco "$destino")" ]] || iguais=nao
    for parte in "${existentes[@]}"; do
      diff -rq "$origem/$parte" "$destino/$parte" > /dev/null 2>&1 || iguais=nao
    done
    if [[ "$iguais" != sim ]]; then
      aviso "A cópia não ficou igual ao original."
      desfazer_mudanca_do_banco "$destino" ""
      return 1
    fi
  fi

  if [[ -f "$INFLUX_CONFIG" ]]; then
    config_antiga="$INFLUX_CONFIG.antes-de-mover-$(date +%Y%m%d%H%M%S)"
    if ! cp -p "$INFLUX_CONFIG" "$config_antiga"; then
      aviso "Não foi possível guardar uma cópia de $INFLUX_CONFIG."
      rm -f -- "$config_antiga"
      desfazer_mudanca_do_banco "$destino" ""
      return 1
    fi
  fi
  if ! gravar_caminhos_do_influx "$destino"; then
    aviso "Não foi possível gravar $INFLUX_CONFIG."
    desfazer_mudanca_do_banco "$destino" "$config_antiga"
    return 1
  fi
  amarrar_influxdb_ao_disco "$destino" || aviso "Atenção: não foi possível fazer o InfluxDB esperar o disco de $destino na partida."

  if ! iniciar_influxdb || ! esperar_influxdb 120; then
    aviso "O InfluxDB não respondeu com o banco em $destino."
    desfazer_mudanca_do_banco "$destino" "$config_antiga"
    return 1
  fi
  depois="$(banco_configurado)"
  if [[ "$depois" != sim && ("$antes" == sim || "$tinha_leituras" == sim) ]]; then
    aviso "O InfluxDB abriu $destino, mas não reconheceu o banco que já existia."
    desfazer_mudanca_do_banco "$destino" "$config_antiga"
    return 1
  fi

  for parte in "${existentes[@]}"; do rm -rf -- "${origem:?}/$parte"; done
  aviso "OK  o banco agora fica em $destino ($(livre_mb_em "$destino") MB livres nesse disco)."
  ((${#existentes[@]} == 0)) || aviso "O banco antigo, em $origem, foi apagado depois da conferência."
  [[ -z "${copia:-}" ]] || aviso "A cópia de segurança ficou em $copia: pode ser apagada quando o painel mostrar os dados antigos."
}

# Ponto de entrada: decide a pasta, confere e move se for preciso.
#   $1  pasta do projeto
#   $2  pasta pedida com --dados (opcional)
colocar_banco_no_disco_do_projeto() {
  local raiz="$1" pedida="${2:-}" atual
  atual="$(pasta_atual_do_banco)"
  escolher_pasta_do_banco "$raiz" "$pedida"
  if [[ "$PASTA_DO_BANCO" == "$atual" ]]; then
    aviso "O banco fica em $atual, no mesmo disco do projeto ($(livre_mb_em "$atual") MB livres)."
    [[ "$atual" == "$INFLUX_DADOS_PADRAO" ]] || amarrar_influxdb_ao_disco "$atual" || true
    return 0
  fi
  conferir_destino_do_banco "$PASTA_DO_BANCO" || return 1
  if [[ "$(particao_de "$PASTA_DO_BANCO")" != "$(particao_de "$raiz")" ]]; then
    aviso "Atenção: $PASTA_DO_BANCO não fica no disco do projeto ($(ponto_de_montagem_de "$raiz"))."
  fi
  mover_banco "$atual" "$PASTA_DO_BANCO"
}

# Rodado direto (e não carregado pelo instalar.sh): só move o banco.
if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  set -euo pipefail
  RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
  PASTA_PEDIDA=""
  while (($# > 0)); do
    case "$1" in
      --dados)
        [[ -n "${2:-}" ]] || { echo "Falta a pasta depois de --dados." >&2; exit 1; }
        PASTA_PEDIDA="$2"
        shift 2
        ;;
      *)
        echo "Uso: sudo bash $0 [--dados PASTA]" >&2
        exit 1
        ;;
    esac
  done
  if [[ $EUID -ne 0 ]]; then
    echo "Rode com sudo: sudo bash \"$RAIZ/servidor/base/pasta-de-dados.sh\"" >&2
    exit 1
  fi
  command -v influxd > /dev/null || { echo "O InfluxDB não está instalado: rode antes o servidor/base/instalar.sh." >&2; exit 1; }
  printf '\n==> Banco da telemetria no disco do projeto\n'
  colocar_banco_no_disco_do_projeto "$RAIZ" "$PASTA_PEDIDA"
fi
