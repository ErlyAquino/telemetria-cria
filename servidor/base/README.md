# Servidor base

O servidor base são três programas que ficam ligados o tempo todo no computador do Espaço CRIA:

| Programa | O que faz | Porta |
| --- | --- | --- |
| **Mosquitto** | Broker MQTT: recebe o que os nós publicam e repassa a quem assinou | 1883 (TCP) |
| **chrony** | Servidor de hora (NTP): acerta o relógio dos nós sem depender da internet | 123 (UDP) |
| **InfluxDB 2** | Banco de séries temporais: guarda cada leitura com a data e a hora | 8086 (TCP) |

O painel web (Node.js) entra na Etapa 2 e usa estes três.

## Antes de instalar

- Um computador com **Ubuntu 22.04 ou mais novo**, ou **Debian 12 ou mais novo**, ligado à internet durante a instalação. Depois, o servidor funciona sem internet. O script foi testado no Ubuntu 26.04, onde instalou o Mosquitto 2.0.22, o chrony 4.8 e o InfluxDB 2.9.1.
- Este repositório clonado na pasta pessoal desse computador, em `~/telemetria-cria` (passo 1.3 do README da raiz). Os comandos abaixo usam esse caminho; quem clonou em outro lugar troca pelo próprio caminho.
- As senhas que serão criadas, anotadas num lugar seguro, fora do repositório:
  - uma para cada usuário MQTT: `servidor`, `ar`, `horta` e `teste`;
  - uma para o administrador do InfluxDB, com pelo menos 8 caracteres.

As senhas aceitam letras sem acento, algarismos e os sinais `. _ @ % + = : , ! ? -`. Outros sinais, como `#`, aspas e barra invertida, são recusados porque mudariam a senha no caminho até o `.env` ou até o `credenciais.h` dos nós.

## Instalação

Em qualquer pasta:

```bash
sudo bash ~/telemetria-cria/servidor/base/instalar.sh
```

Num Debian instalado com senha de root, o `sudo` pode não existir. Nesse caso, entre como root com `su -` e rode `bash /home/SEU_USUARIO/telemetria-cria/servidor/base/instalar.sh` (para o root, o `~` é outra pasta).

O script faz, em ordem:

1. Instala os pacotes `mosquitto`, `mosquitto-clients`, `chrony`, `curl`, `gnupg` e `python3`.
2. Copia `mqtt/mosquitto.exemplo.conf` para `/etc/mosquitto/conf.d/cria.conf` e `mqtt/acl` para `/etc/mosquitto/acl`. Pede a senha de cada usuário MQTT e grava todas em `/etc/mosquitto/senhas`.
3. Copia `servidor/base/chrony-cria.conf` para `/etc/chrony/conf.d/cria.conf`, para o chrony atender os nós da rede local mesmo sem internet.
4. Acrescenta o repositório oficial da InfluxData (conferindo a impressão digital da chave), instala o InfluxDB 2 e a ferramenta `influx`, põe o banco no disco do projeto (veja [Onde ficam os dados](#onde-ficam-os-dados)), cria a organização `cria` e o bucket `telemetria`, sem prazo de validade, e gera um token que só lê e escreve nesse bucket.
5. Libera as portas 1883, 123 e 8086 no firewall, se o `ufw` estiver ativo, e faz um autoteste.

As senhas do usuário MQTT `servidor` e do usuário `teste`, e o token do InfluxDB, são gravados no `.env` da raiz do repositório. Esse arquivo pertence ao dono do repositório, só ele pode ler (permissão 600), e está no `.gitignore`.

O script pode ser rodado de novo: usuários, senhas e configuração do InfluxDB que já existirem são mantidos. Se o `.env` tiver se perdido, ele cria um token novo para o servidor; as senhas MQTT, porém, precisam ser digitadas de novo no `.env` à mão.

### O autoteste

No fim, o script confere quatro coisas e precisa mostrar quatro linhas com `OK` (as três primeiras podem dizer `FALHA`):

- o usuário `servidor` recebe o que o projeto `teste` publica;
- o usuário `teste` não consegue publicar no projeto `horta` (a ACL funciona);
- o broker recusa quem chega sem usuário e senha;
- o InfluxDB responde.

## Onde ficam os dados

O banco fica no disco em que o projeto foi instalado. O instalador compara a partição da pasta do projeto com a partição do banco:

- **O projeto está no disco do sistema** (o caso de quem clonou em `~/telemetria-cria` num computador com um disco só): o banco fica em `/var/lib/influxdb`, onde o pacote do InfluxDB o põe.
- **O projeto está em outro disco** (um disco de dados, por exemplo `/dados/Projetos/telemetria-cria`): o banco vai para a pasta `telemetria-cria-dados`, ao lado da pasta do projeto (no exemplo, `/dados/Projetos/telemetria-cria-dados/influxdb`). Se o usuário `influxdb` não consegue entrar ali, a pasta é criada na raiz desse disco.

Para escolher a pasta, acrescente `--dados PASTA` ao comando do instalador; o banco fica em `PASTA/influxdb`. O caminho precisa ser completo e sem espaços, num disco do Linux (ext4, btrfs, xfs): discos do Windows (NTFS, exFAT, FAT) não servem.

Numa instalação que já existe, o banco é movido sem reinstalar nada e sem internet:

```bash
sudo bash ~/telemetria-cria/servidor/base/pasta-de-dados.sh
```

O script primeiro faz um backup com o banco ligado, na pasta `telemetria-cria-dados`; se o backup falhar, ele não para o banco. Depois para o InfluxDB, copia o banco, confere a cópia arquivo por arquivo, aponta o `/etc/influxdb/config.toml` para a pasta nova e religa o InfluxDB. O original só é apagado depois que o InfluxDB abre a cópia e reconhece a configuração que já existia; se algo falhar, o banco continua onde estava. Durante a cópia o servidor da telemetria guarda as leituras na memória (por até 2 h) e as grava quando o banco volta. O InfluxDB também passa a esperar o disco do banco estar montado antes de subir.

Não apague nem renomeie a pasta `telemetria-cria-dados`: o banco é ela.

O que continua fora do disco do projeto:

| O quê | Onde | Tamanho |
| --- | --- | --- |
| Mensagens guardadas pelo broker | `/var/lib/mosquitto` | Poucos MB: o limite é de 20.000 mensagens |
| Registros do sistema | `/var/log` e o journal | Com rodízio do próprio sistema |
| Configuração e senhas dos serviços | `/etc` e `/root/.influxdbv2` | Arquivos pequenos |
| Node.js e pacotes do `npm` | `~/.nvm` e `~/.npm` | Cerca de 1 GB |
| Software Arduino e pacotes de placas | `~/.arduino15` e `~/.cache/arduino` | Cerca de 10 GB com o pacote do ESP32 |

As fotos da câmera ficam em `servidor/imagens/`, dentro do projeto (ou na pasta do `IMAGENS_DIR` do `.env`).

### Se o disco encher

Com o disco do banco cheio, o InfluxDB recusa as gravações e pode parar. O painel continua abrindo, mas a rota `/saude` passa a responder com falha, e o servidor descarta as leituras que esperarem mais de 2 h. Foi o que aconteceu em 09/12/2026: veja [`decisoes/2026-12-09-banco-no-disco-do-projeto.md`](../../decisoes/2026-12-09-banco-no-disco-do-projeto.md).

1. Veja quanto há livre em cada disco e o que ocupa a pasta pessoal:

   ```bash
   df -h / /home "$(dirname "$(grep -oP 'engine-path = "\K[^"]+' /etc/influxdb/config.toml)")"
   du -xsh ~/.[!.]* ~/* 2>/dev/null | sort -rh | head
   ```

2. Libere espaço. O que costuma pesar é o que os programas baixam para a pasta pessoal (`~/.arduino15`, `~/.cache`, `~/.npm`), e não o banco.
3. Religue o InfluxDB. Depois de várias falhas seguidas, o systemd desiste de reiniciá-lo sozinho:

   ```bash
   sudo systemctl reset-failed influxdb && sudo systemctl start influxdb
   ```

4. **Faça um backup em seguida, antes de qualquer outro reinício.** O disco cheio pode deixar estragado o arquivo de espera do banco (WAL). Nesse caso, o que for gravado depois de religar some no reinício seguinte do InfluxDB, seja ele pedido, por atualização ou por queda de energia. O backup obriga o InfluxDB a passar tudo para os arquivos definitivos. Troque a pasta por uma num disco com espaço:

   ```bash
   sudo influx backup ~/copia-do-banco-$(date +%F)
   ```

5. Confira: `systemctl is-active influxdb` responde `active`, e `curl -s http://localhost:3000/saude` mostra `"gravacaoEmDia":true`.

Para saber se o WAL ficou estragado, procure `File corrupt` no registro: `journalctl -u influxdb | grep "File corrupt"`.

## Depois de instalar

- **Reserve um IP fixo para o servidor** no ponto de acesso dedicado (reserva de DHCP pelo endereço MAC). É esse IP que vai no `MQTT_HOST` do `credenciais.h` de cada nó e que os nós usam como servidor NTP. O script mostra os endereços do computador no final.
- **Ligue o computador no no-break.** O critério de disponibilidade (95% em 24 h) depende disso.
- **Guarde uma cópia de `/root/.influxdbv2/configs`** num lugar seguro, fora do repositório. O InfluxDB guarda os tokens só de forma cifrada, e esse arquivo é o único lugar com o token de administrador.

## Como testar com o nó simulado

O nó simulado faz o papel de um ESP32 enquanto as placas não chegam. Ele fica em `servidor/ferramentas/no-simulado.js` e precisa do Node.js 22 ou mais novo. No Ubuntu, instale o Node.js 22 pelo nvm (passo 1.5 do README da raiz), porque a versão do `apt` costuma ser antiga.

Num terminal, acompanhe tudo o que chega ao broker, com o usuário do servidor:

```bash
mosquitto_sub -h localhost -u servidor -P 'SENHA_DO_SERVIDOR' -t 'cria/#' -v -c -i observador
```

O `-c -i observador` abre uma sessão persistente: se este terminal ou o broker cair, o broker guarda as leituras que chegarem nesse meio-tempo e as entrega quando o observador voltar. O servidor da telemetria assina do mesmo jeito, com QoS 0 (veja `decisoes/2026-10-18-servidor-assina-com-qos-0.md`). Quando terminar os testes, apague essa sessão para o broker não seguir guardando mensagens para ela: rode o mesmo comando sem o `-c` e feche com Ctrl+C.

Em outro terminal:

```bash
cd ~/telemetria-cria/servidor
npm install
npm run simulador
```

O simulador usa o projeto e a senha que estão em `SIMULADOR_PROJETO` e `SIMULADOR_SENHA` no `.env`. Por padrão ele é o nó `cria/teste/no1` e publica uma temperatura a cada 10 s. Outras opções:

```bash
# Imita o nó da solução nutritiva da horta, dentro do projeto teste, a cada 2 s
npm run simulador -- --no no1 --perfil horta-no1 --intervalo 2

# Descarta 1% das leituras de propósito, para testar a conta da perda de pacotes
npm run simulador -- --perda 0.01
```

O que observar no terminal do `mosquitto_sub`:

- **`status online`** assim que o simulador conecta.
- **Uma linha por leitura**, com `seq` crescendo de 1 em 1.
- **Queda do broker:** pare o broker com `sudo systemctl stop mosquitto`, espere algumas leituras e ligue de novo com `sudo systemctl start mosquitto`. As leituras feitas durante a queda chegam de uma vez, com `"fila":1`, sem pular nenhum `seq`.
- **Queda do nó:** feche o terminal do simulador sem Ctrl+C. O broker publica `status offline` sozinho: é o LWT.

## Comandos úteis

| Para | Comando |
| --- | --- |
| Ver se os serviços estão de pé | `systemctl status mosquitto chrony influxdb` |
| Ver os últimos erros do broker | `journalctl -u mosquitto -n 50` |
| Criar ou trocar a senha de um usuário MQTT | `sudo mosquitto_passwd /etc/mosquitto/senhas NOME` e depois `sudo systemctl restart mosquitto` (veja a nota abaixo) |
| Ver os nós que pediram hora | `sudo chronyc clients` |
| Ver o estado do relógio | `chronyc tracking` |
| Ver os buckets do InfluxDB | `sudo influx bucket list` |
| Ver em que pasta o banco está | `grep engine-path /etc/influxdb/config.toml` |
| Ver o espaço livre no disco do banco | `df -h "$(dirname "$(grep -oP 'engine-path = "\K[^"]+' /etc/influxdb/config.toml)")"` |
| Abrir a interface do InfluxDB | `http://IP_DO_SERVIDOR:8086` no navegador, com o usuário administrador |

Um usuário MQTT novo serve para um projeto novo do catálogo e precisa ter o mesmo nome do projeto (veja `mqtt/catalogo-topicos.md`, seção 5). A ACL não muda.

**Nota sobre o `mosquitto_passwd`.** Ao mexer no arquivo de senhas, ele pode avisar que o dono do arquivo não é o root e sugerir um `chown root`. O aviso é esperado: **não siga a sugestão**. O broker lê esse arquivo como usuário `mosquitto`, e o dono precisa continuar sendo ele. Se o dono tiver mudado, volte com `sudo chown mosquitto:mosquitto /etc/mosquitto/senhas`. Ao trocar a senha do usuário `servidor` ou do `teste`, atualize também a `MQTT_SENHA` ou a `SIMULADOR_SENHA` no `.env`.
