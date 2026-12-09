# O banco fica no disco em que o projeto foi instalado

**Data:** 09/12/2026

**O que foi decidido.** O instalador (`servidor/base/instalar.sh`) passa a conferir em que disco o projeto está. Se for um disco diferente do disco do sistema, o banco (InfluxDB) sai de `/var/lib/influxdb` e vai para a pasta `telemetria-cria-dados`, ao lado da pasta do projeto. O servidor também deixa de escrever um aviso por tentativa de gravação com falha: a primeira sai na hora e as seguintes viram um resumo por minuto.

## O que aconteceu em 09/12/2026

O computador do servidor tem duas partições: a do sistema (`/`, 55 GB), onde ficam também a pasta pessoal e o `/var`, e a de dados (`/dados`, 179 GB), onde o projeto foi clonado. O banco e os registros do sistema ficavam na primeira, a menor. O ensaio de 24 h de 03/12 já tinha terminado com essa partição 98% cheia, e a pendência "liberar espaço no disco do servidor" ficou anotada em `validacao/ensaio-final-24h-2026-12-03/caderno.md`.

| Hora | O que houve |
| --- | --- |
| 11h05min43 | A partição do sistema chega a zero de espaço livre. O InfluxDB não consegue criar uma pasta nova dentro do banco (`no space left on device`) e passa a recusar toda gravação |
| 11h05 a 12h00 | O servidor tenta de novo várias vezes por segundo e escreve um aviso por tentativa; o InfluxDB faz o mesmo. São cerca de 245 mil linhas no `/var/log/syslog` nesse intervalo, no mesmo disco cheio. Depois disso o próprio registro para de gravar |
| 13h31 | Esgotadas as 2 h de tentativas, o servidor começa a descartar as leituras mais antigas |
| À tarde | O processo do InfluxDB cai e o systemd desiste de reiniciá-lo |
| Cerca de 15h27 | 16,3 GB de arquivos de programas saem da pasta pessoal para `/dados`; a partição do sistema volta a ter 17 GB livres |
| 15h30min27 | O InfluxDB é religado à mão (`sudo systemctl reset-failed influxdb && sudo systemctl start influxdb`). O servidor entrega as leituras das últimas 2 h, que estavam na memória |
| 15h57min27 | O banco é movido para `/dados` com a primeira versão do `pasta-de-dados.sh`, que parava o InfluxDB sem copiá-lo antes. Ao religar, o InfluxDB joga fora tudo o que tinha gravado desde 15h30 |
| 16h04min02 | Um backup com o banco ligado (`sudo influx backup`) passa as leituras para os arquivos definitivos e elimina o arquivo estragado |

**O que encheu o disco.** Não foi o banco. Foram arquivos que os programas de trabalho guardam na pasta pessoal, que divide a partição com o sistema:

| Pasta | Tamanho | De quem é |
| --- | --- | --- |
| `~/.arduino15` | 8,0 GB | Pacotes de placas do software Arduino (o do ESP32 é o maior) |
| `~/.cache/uv` | 5,5 GB | Pacotes Python baixados pelo `uv` |
| `~/.cache/arduino` | 1,7 GB | Compilações do software Arduino |
| `~/.cache/ms-playwright` | 0,7 GB | Navegadores do Playwright |
| `~/.npm` | 0,4 GB | Pacotes baixados pelo `npm` |
| `~/.cache/pip` | 0,2 GB | Pacotes Python baixados pelo `pip` |

O banco foi quem parou porque estava na mesma partição. O tamanho dele não foi medido (a pasta só pode ser lida com `sudo`).

**O que se perdeu.**

- O banco não tem leituras entre 11h05min40 e 15h57min28 (4 h 52 min). Foram duas perdas:
  - de 11h05 a 13h31, o servidor descartou 9.911 linhas depois de 2 h tentando gravar;
  - de 13h31 a 15h57, cerca de 9,8 mil leituras chegaram a ser gravadas, pela espera de 2 h do servidor, e sumiram no reinício das 15h57 (veja abaixo).
- A rota `/saude` respondeu com falha 528 vezes seguidas no verificador de disponibilidade (`validacao/dados/disponibilidade-2026-12-09.jsonl`), ou 4 h 24 min.
- Foram 2.176.801 tentativas de gravação com falha em 4 h 25 min, cada uma com uma linha de aviso.
- O painel e o broker continuaram no ar; os nós não reiniciaram.

**A segunda perda.** O InfluxDB grava primeiro num arquivo de espera (WAL) e só de tempos em tempos passa os dados para os arquivos definitivos; com 66 leituras por minuto, isso leva dias. O disco cheio deixou um registro pela metade no fim do WAL. No reinício das 15h30, o InfluxDB avisou (`File corrupt ... unexpected EOF`, na posição 1.613.797 do arquivo) e continuou escrevendo no mesmo arquivo. No reinício das 15h57, a leitura do WAL parou na mesma posição (`File corrupt ... snappy: corrupt input`) e tudo o que vinha depois, mais de 1 MB de leituras, foi descartado. A cópia feita pela mudança estava igual ao original, arquivo por arquivo: a perda veio do reinício, e aconteceria em qualquer outro (uma queda de energia, uma atualização). O comportamento foi reproduzido num InfluxDB de teste (v2.10.1), e a opção `storage-wal-flush-on-shutdown` não o evitou.

O que protege é pedir um backup com o banco ligado: para atendê-lo, o InfluxDB passa o WAL para os arquivos definitivos e apaga o WAL antigo. No teste, depois do backup, nenhum reinício perdeu leituras.

## Por quê

O critério de disponibilidade depende de o banco gravar. O banco é o único dado da telemetria que cresce sem parar e que não pode ser refeito, e ele estava no disco que qualquer outro programa do computador pode encher. No disco do projeto, quem instala já escolheu quanto espaço a telemetria tem.

O aviso por tentativa piorava o problema: com o banco parado, o servidor escrevia no disco cheio cerca de 140 linhas por segundo, o bastante para encher de novo, em poucos dias, o espaço que fosse liberado.

## Como ficou

- **Banco.** O instalador compara a partição do projeto com a do banco. Se forem a mesma, nada muda. Se não forem, ele faz um backup com o banco ligado (se o backup falhar, o banco não é parado), para o InfluxDB, copia o banco para `telemetria-cria-dados/influxdb`, confere a cópia arquivo por arquivo, aponta o `/etc/influxdb/config.toml` para a pasta nova e religa. O original só é apagado depois que o InfluxDB abre a cópia e reconhece a configuração que já existia; se algo falhar, tudo volta a ser como antes. As regras estão em `servidor/base/pasta-de-dados.sh`, que também roda sozinho numa instalação que já existe.
- **Partida.** O InfluxDB passa a esperar o disco do banco estar montado (`RequiresMountsFor`), para não criar um banco vazio na pasta desmontada.
- **Registro.** `servidor/src/avisos.js` resume os avisos repetidos. Num teste de 65 s com o banco fora do ar, 603 tentativas com falha geraram 2 linhas. Os totais exatos continuam na rota `/saude`.
- **Fotos.** Já ficavam em `servidor/imagens/`, dentro do projeto, com espaço mínimo conferido antes de cada gravação.

- **Depois de um disco cheio.** O roteiro de recuperação passa a incluir um backup logo depois de religar o InfluxDB, antes de qualquer outro reinício.

## O que continua fora do disco do projeto

| O quê | Onde | Por que fica |
| --- | --- | --- |
| Mensagens guardadas pelo broker | `/var/lib/mosquitto` | Limitadas a 20.000 mensagens (`max_queued_messages`): poucos MB |
| Registros do sistema | `/var/log` e o journal | São do sistema operacional, com rodízio próprio |
| Configuração e senhas dos serviços | `/etc` e `/root/.influxdbv2` | Arquivos pequenos, que não crescem |
| Node.js e pacotes do `npm` | `~/.nvm` e `~/.npm` | Cerca de 1 GB; são programas, não dados |
| Software Arduino e pacotes de placas | `~/.arduino15` e `~/.cache/arduino` | Cerca de 10 GB com o pacote do ESP32; só no computador que grava as placas |

## O que se perde

O banco deixa de estar no lugar que a documentação do InfluxDB indica: quem for procurá-lo precisa olhar o `engine-path` em `/etc/influxdb/config.toml`. Apagar ou renomear a pasta `telemetria-cria-dados` apaga o banco. O instalador não cuida dos programas da última tabela: num computador com a pasta pessoal numa partição pequena, o software Arduino sozinho ocupa cerca de 10 GB dela.
