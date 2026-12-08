# Rede de Telemetria do Espaço CRIA

Software da **Rede de telemetria do Espaço CRIA**: uma plataforma aberta de monitoramento para projetos de IoT, desenvolvida por professor e estudantes da **ETE Epitácio Pessoa** (Cabo de Santo Agostinho, PE).

Projeto aprovado no **Edital nº 19/2026-FACEPE (Espaços CRIA)**, processo ARC-0645-1.03/26, com vigência de 01/07 a 31/12/2026. Coordenação: Erly José da Costa Aquino.

## Instalação passo a passo

Do computador vazio até o primeiro sensor aparecendo no painel. O roteiro vale para **Linux Mint 22** e para o **Ubuntu a partir do 22.04**, com internet durante a instalação. Ao passar o mouse sobre uma caixa de comando, aparece no canto direito um botão que **copia o comando**: copie, cole no terminal com <kbd>Ctrl</kbd> + <kbd>Shift</kbd> + <kbd>V</kbd> e aperte <kbd>Enter</kbd>. Rode um comando de cada vez, na ordem.

Duas palavras aparecem muito: **nó** é cada plaquinha com sensor que envia medidas pelo Wi-Fi; **broker** é o programa que recebe as mensagens dos nós (aqui, o Mosquitto).

<table>
  <tr>
    <td align="center"><a href="#1-instalar-o-servidor"><b>1</b><br>Instalar<br>o servidor</a></td>
    <td align="center"><a href="#2-configurar"><b>2</b><br>Configurar</a></td>
    <td align="center"><a href="#3-ligar-e-testar"><b>3</b><br>Ligar<br>e testar</a></td>
    <td align="center"><a href="#4-conectar-o-primeiro-sensor"><b>4</b><br>Conectar o<br>primeiro sensor</a></td>
    <td align="center"><a href="#5-fazer-o-painel-ligar-sozinho"><b>5</b><br>Fazer o painel<br>ligar sozinho</a></td>
    <td align="center"><a href="#se-algo-der-errado"><b>?</b><br>Se algo<br>der errado</a></td>
  </tr>
</table>

Este passo a passo saiu do roteiro do vídeo de instalação, que traz mais explicações: em [PDF](tutoriais/roteiro-video-novo-no/roteiro.pdf) ou [aqui no GitHub](tutoriais/roteiro-video-novo-no/roteiro.md). Os comandos das partes 1 a 4, um por linha, estão em [`comandos.txt`](tutoriais/roteiro-video-novo-no/comandos.txt). Para Windows e para entender cada tecnologia, veja o [guia completo](tutoriais/02-guia-completo.md).

### 1. Instalar o servidor

O servidor é o computador que recebe e guarda as medidas. Abra o terminal com <kbd>Ctrl</kbd> + <kbd>Alt</kbd> + <kbd>T</kbd>.

**1.1 Instale o Git**, o programa que baixa o projeto. O `sudo` pede a senha que você usa para entrar no computador. No Linux Mint aparecem asteriscos enquanto ela é digitada; no Ubuntu não aparece nada.

```bash
sudo apt update && sudo apt install -y git
```

**1.2 Libere o cabo USB** para o seu usuário conversar com as placas. Só vale depois de reiniciar o computador (passo 1.7).

```bash
sudo usermod -aG dialout $USER
```

**1.3 Baixe o projeto** e entre na pasta dele. São mais de 300 MB, por causa das fotos da horta: pode demorar alguns minutos.

```bash
git clone https://github.com/ErlyAquino/telemetria-cria.git && cd telemetria-cria
```

**1.4 Rode o instalador.** Ele instala e configura os três programas do servidor: o Mosquitto (recebe as mensagens dos sensores), o chrony (dá a hora certa) e o InfluxDB (guarda as medidas). Antes, escolha e anote num papel **cinco senhas**, só com letras sem acento e números: uma para o usuário `servidor`, uma para cada projeto (`ar`, `horta` e `teste`) e uma, de pelo menos 8 caracteres, para o administrador do banco de dados. O instalador pede cada uma duas vezes, e nada aparece enquanto elas são digitadas. Entre a quarta e a quinta senha ele pergunta o nome do usuário administrador: só aperte <kbd>Enter</kbd>, para aceitar `admin`. Guarde o papel: só as senhas do `servidor` e do `teste` ficam salvas no computador.

```bash
cd ~/telemetria-cria && sudo bash servidor/base/instalar.sh
```

No fim, o instalador faz um teste. Precisam aparecer quatro linhas com `OK`:

```text
OK  o servidor recebe o que o projeto 'teste' publica.
OK  o usuário 'teste' não publica fora do próprio projeto.
OK  o broker recusa conexões sem senha.
OK  o InfluxDB responde.
```

**1.5 Instale o Node.js**, o programa que faz o painel funcionar. São três comandos, um de cada vez. O primeiro instala o nvm, um instalador de Node.js; o segundo faz o terminal reconhecê-lo; o terceiro instala o Node.js 22.

```bash
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.3/install.sh | bash
```

```bash
source ~/.bashrc
```

```bash
nvm install 22
```

**1.6 Baixe as bibliotecas do painel.**

```bash
cd ~/telemetria-cria/servidor && npm install
```

**1.7 Reinicie o computador**, para a permissão do cabo USB valer. Depois, abra o terminal de novo.

### 2. Configurar

Não há arquivo para editar: o instalador já guardou no arquivo `.env` as senhas que o painel usa. Faltam duas conferências.

**2.1 Descubra o endereço do servidor na rede.** É um número parecido com `192.168.0.10`; se aparecer mais de um, vale o que começa com `192.168.`. Anote: ele vai no navegador e no programa da placa.

```bash
hostname -I
```

**2.2 Veja se o firewall está ligado.**

```bash
sudo ufw status
```

Se a resposta for `Estado: inativo` (ou `Status: inactive`), não há nada a fazer. Se for `Estado: ativo` (ou `Status: active`), libere a entrada do painel:

```bash
sudo ufw allow 3000/tcp
```

### 3. Ligar e testar

**3.1 Confira os três programas do servidor.** A resposta precisa ser `active`, três vezes.

```bash
systemctl is-active mosquitto influxdb chrony
```

**3.2 Ligue o painel.** Essa janela do terminal fica ocupada; fechá-la desliga o painel.

```bash
cd ~/telemetria-cria/servidor && npm start
```

As três últimas linhas dizem que o banco respondeu, o painel abriu e a rede de mensagens conectou:

```text
InfluxDB: respondendo em http://localhost:8086
Painel: http://localhost:3000  (saúde em /saude)
MQTT: conectado a localhost:1883 como "servidor" (sessão nova)
```

Da segunda vez em diante, a última linha termina com `(sessão anterior retomada)`.

**3.3 Teste com um sensor de mentira.** Abra outra aba do terminal com <kbd>Ctrl</kbd> + <kbd>Shift</kbd> + <kbd>T</kbd> e ligue o simulador, que envia uma temperatura inventada a cada 2 segundos:

```bash
cd ~/telemetria-cria/servidor && npm run simulador -- --intervalo 2
```

**3.4 Abra o painel no navegador**, em qualquer computador ou celular da mesma rede. Troque o número pelo endereço do passo 2.1:

```text
http://192.168.0.10:3000
```

O cartão `teste/no1` aparece on-line, com o gráfico andando. O painel também mostra um cartão `teste/no10`, sem medidas: são as fotos da horta da escola, que vêm junto com o projeto. Para desligar o simulador, volte à aba dele e aperte <kbd>Ctrl</kbd> + <kbd>C</kbd>.

### 4. Conectar o primeiro sensor

O exemplo é um ESP32 que mede a tensão de um potenciômetro. Material: placa ESP32 DevKit V1, cabo USB de dados, protoboard, potenciômetro de 10 kΩ e 5 fios: 3 macho-fêmea (laranja, preto e amarelo) e 2 macho-macho curtos (laranja e preto). A placa usa Wi-Fi de 2,4 GHz e precisa estar na mesma rede do servidor.

**4.1 Baixe o software Arduino** (Arduino IDE) em [arduino.cc/en/software](https://www.arduino.cc/en/software), no formato **AppImage 64 bits** para Linux. O arquivo vai para a pasta Downloads.

**4.2 Copie a biblioteca da rede** para a pasta onde o software Arduino procura bibliotecas. Use a aba do terminal que ficou livre. Repita este comando sempre que o projeto for atualizado:

```bash
mkdir -p ~/Arduino/libraries && cp -rT ~/telemetria-cria/firmware/biblioteca-cria ~/Arduino/libraries/CriaTelemetria
```

**4.3 Abra o software Arduino.** Essa aba do terminal fica ocupada enquanto ele estiver aberto.

```bash
chmod +x ~/Downloads/arduino-ide_*_Linux_64bit.AppImage && ~/Downloads/arduino-ide_*_Linux_64bit.AppImage
```

**4.4 Faça três ajustes dentro do software Arduino:**

1. Em **Arquivo → Preferências**, no campo **URLs do Gerenciador de Placas Adicionais**, cole este endereço:

   ```text
   https://espressif.github.io/arduino-esp32/package_esp32_index.json
   ```

2. Em **Ferramentas → Placa → Gerenciador de Placas**, procure **esp32**, da Espressif Systems, escolha a versão **3.3.12** e clique em **Instalar**.
3. Em **Ferramentas → Gerenciar bibliotecas**, procure **PubSubClient**, de Nick O'Leary, e clique em **Instalar**.

**4.5 Monte o circuito**, com a placa desligada do cabo USB e a entrada USB dela virada para você. Use as linhas vermelha e azul de baixo da protoboard.

<table>
  <tr>
    <th>Ordem</th><th>Fio</th><th>Sai de</th><th>Vai para</th>
  </tr>
  <tr><td>1</td><td>Laranja</td><td>Pino <code>3V3</code> da placa: o último do lado direito, embaixo</td><td>Linha vermelha de baixo</td></tr>
  <tr><td>2</td><td>Preto</td><td>Pino <code>GND</code> da placa: logo acima do <code>3V3</code></td><td>Linha azul de baixo</td></tr>
  <tr><td>3</td><td>Sem fio</td><td>Potenciômetro</td><td>Encaixe os três pinos na protoboard, cada um numa coluna</td></tr>
  <tr><td>4</td><td>Preto curto</td><td>Furo abaixo do pino da esquerda do potenciômetro, na mesma coluna</td><td>Linha azul de baixo</td></tr>
  <tr><td>5</td><td>Laranja curto</td><td>Furo abaixo do pino da direita, na mesma coluna</td><td>Linha vermelha de baixo</td></tr>
  <tr><td>6</td><td>Amarelo</td><td>Furo abaixo do pino do meio, na mesma coluna</td><td>Pino <code>D34</code> da placa: o quarto do lado esquerdo, de cima para baixo</td></tr>
</table>

<table>
  <tr>
    <td align="center"><img src="tutoriais/roteiro-video-novo-no/esquemas/saida/01_alimentacao.png" alt="ESP32 ao lado da protoboard, com um fio laranja e um preto até as linhas de baixo" width="400"><br>Itens 1 e 2 da tabela</td>
    <td align="center"><img src="tutoriais/roteiro-video-novo-no/esquemas/saida/02_potenciometro.png" alt="A mesma montagem com o potenciômetro, os dois fios curtos e o fio amarelo até o pino D34" width="400"><br>Itens 3 a 6 da tabela</td>
  </tr>
</table>

Clique numa figura para ampliar. Nunca ligue o potenciômetro no pino `VIN`, que tem 5 V: o pino `D34` aguenta até 3,3 V.

**4.6 Abra o programa.** No software Arduino, em **Arquivo → Abrir**, escolha `no-potenciometro.ino`, na pasta `telemetria-cria/tutoriais/roteiro-video-novo-no/no-potenciometro`. Ele abre numa janela nova: feche a janela vazia.

**4.7 Crie a guia das credenciais.** Clique no botão **⋯**, à direita das guias, escolha **Nova Guia**, dê o nome `credenciais.h` e cole estas seis linhas:

```cpp
#define WIFI_SSID    "nome-do-wifi"
#define WIFI_SENHA   "senha-do-wifi"
#define MQTT_HOST    "192.168.0.10"
#define MQTT_PORTA   1883
#define MQTT_USUARIO "teste"
#define MQTT_SENHA   "senha-do-projeto"
```

Troque quatro valores, sempre entre as aspas: o nome e a senha do Wi-Fi, o endereço do servidor (passo 2.1) e a senha do projeto `teste` (passo 1.4). Na primeira guia, a linha `CriaNo no("teste", "no14");` traz o número do nó: serve qualquer número que ainda não esteja no painel.

**4.8 Envie o programa para a placa.**

1. Ligue a placa no computador com o cabo USB.
2. Em **Ferramentas → Placa → esp32**, escolha **DOIT ESP32 DEVKIT V1**.
3. Em **Ferramentas → Porta**, escolha a porta USB que apareceu, em geral `/dev/ttyUSB0`.
4. Clique no botão da seta para a direita (**→**), no alto da janela, ou aperte <kbd>Ctrl</kbd> + <kbd>U</kbd>. O primeiro envio demora alguns minutos. Se parar em `Connecting...`, segure o botão **BOOT** da placa.
5. Abra **Ferramentas → Monitor Serial**, escolha **115200 baud** e aperte o botão **EN** da placa.

A placa conta o que está fazendo. Entre outras, saem estas linhas:

```text
[cria] Wi-Fi conectado, IP 192.168.0.23
[cria] conectado ao broker; status online em cria/teste/no14/status
[cria] relógio acertado: 2026-12-08 13:05:42 UTC
[cria] cria/teste/no14/tensao {"valor":1.652,"unidade":"V", ...}
```

A hora pode levar até meio minuto para chegar; antes dela, nada é medido.

**4.9 Olhe o painel.** O cartão `teste/no14` aparece sozinho, sem nenhuma mudança no servidor. Gire o potenciômetro e o gráfico acompanha.

### 5. Fazer o painel ligar sozinho

O painel desliga quando a janela do `npm start` é fechada. Para ele ligar sozinho com o computador, instale o serviço que vem no projeto.

**5.1 Pare o painel:** no terminal do `npm start`, aperte <kbd>Ctrl</kbd> + <kbd>C</kbd>.

**5.2 Copie o arquivo do serviço:**

```bash
mkdir -p ~/.config/systemd/user && cp ~/telemetria-cria/servidor/ferramentas/systemd/telemetria-servidor.service ~/.config/systemd/user/
```

**5.3 Acerte os caminhos do arquivo.** Este comando escreve, na cópia, a pasta do servidor e o caminho do Node.js deste computador:

```bash
NODE=$(which node) && sed -i "s|^WorkingDirectory=.*|WorkingDirectory=$HOME/telemetria-cria/servidor|; s|^ExecStart=.*|ExecStart=$NODE src/servidor.js|" ~/.config/systemd/user/telemetria-servidor.service
```

**5.4 Confira o resultado.** As duas linhas precisam trazer o nome do seu usuário:

```bash
grep -E "WorkingDirectory|ExecStart" ~/.config/systemd/user/telemetria-servidor.service
```

A resposta é parecida com esta. Não é para colar:

```text
WorkingDirectory=/home/SEU_USUARIO/telemetria-cria/servidor
ExecStart=/home/SEU_USUARIO/.nvm/versions/node/v22.X.Y/bin/node src/servidor.js
```

**5.5 Ligue o serviço:**

```bash
systemctl --user daemon-reload && systemctl --user enable --now telemetria-servidor.service && loginctl enable-linger $USER
```

Para conferir, este comando deve mostrar `active (running)`:

```bash
systemctl --user status telemetria-servidor --no-pager
```

### Se algo der errado

<details>
<summary><b>No servidor</b></summary>

| O que acontece | O que conferir |
| --- | --- |
| O autoteste do instalador mostra `FALHA` | Rode o instalador de novo (passo 1.4): ele mantém o que já foi feito e refaz o teste. Se continuar, veja o motivo com `sudo journalctl -u mosquitto -n 50` |
| `Comando 'nvm' não encontrado` | Feche o terminal e abra outro |
| O `npm start` diz `Falta MQTT_SENHA no .env` | O instalador não terminou: rode-o de novo. Se a mensagem continuar, veja [`servidor/base/README.md`](servidor/base/README.md) |
| O `npm start` termina com `EADDRINUSE` | Já existe um painel ligado, em outra janela ou como serviço |
| O painel abre no servidor, mas não no celular | O celular está em outro Wi-Fi, ou o firewall está ativo e a porta 3000 não foi liberada (passo 2.2) |

</details>

<details>
<summary><b>No software Arduino</b></summary>

| O que acontece | O que conferir |
| --- | --- |
| O software Arduino não abre | Acrescente `--no-sandbox` no fim do comando que o abre. No Ubuntu, instale antes um componente: `sudo apt install -y libfuse2t64` (no 22.04, `sudo apt install -y libfuse2`) |
| Os menus estão em inglês | Em **File → Preferences**, troque **Language** para português e reinicie o programa |
| Nenhuma porta aparece no menu **Ferramentas** | O cabo USB é só de carga: troque por um de dados. O comando `ls /dev/ttyUSB*` mostra se o computador enxerga a placa |
| O envio falha com `Permission denied` | Faltou reiniciar o computador depois do passo 1.2, ou o Monitor Serial de outra janela está usando a porta |
| Erro `Falta o credenciais.h` | A guia nova não se chama exatamente `credenciais.h` |
| Erro `CriaTelemetria.h: No such file or directory` | A biblioteca da rede não foi copiada (passo 4.2) |

</details>

<details>
<summary><b>No Monitor Serial e no painel</b></summary>

| O que acontece | O que conferir |
| --- | --- |
| `rede não encontrada` | O nome do Wi-Fi está escrito diferente, ou a rede é só de 5 GHz |
| `o ponto de acesso recusou a conexão` | A senha do Wi-Fi está errada |
| `usuário ou senha recusados` | A senha do projeto `teste` está errada |
| `servidor não respondeu` | O endereço do servidor está errado, o servidor está desligado ou o endereço dele mudou: confira com `hostname -I` e reserve o endereço no roteador ([guia completo](tutoriais/02-guia-completo.md), seção 13.5) |
| `esperando a hora do servidor` | Confira o relógio do servidor com `systemctl is-active chrony` |
| O número no painel fica parado perto de 0 V ou de 3,3 V | O fio amarelo está num pino da ponta do potenciômetro. Ele vai no pino do meio |
| O número muda sozinho, sem girar o botão | O fio amarelo está solto |
| O cartão do nó fica alternando entre on-line e off-line | Outro nó usa o mesmo número. Escolha outro |

</details>

## O que o sistema faz

Sensores ligados a microcontroladores leem grandezas do ambiente (temperatura, umidade, gases, pH, condutividade, vazão, nível de água etc.) e enviam as medidas para um servidor local. O servidor guarda as séries temporais e mostra tudo em um painel web em tempo real, com exportação em CSV.

O produto é a plataforma, em três peças:

1. **O servidor da escola**: broker MQTT, banco de séries temporais e painel web.
2. **A biblioteca-padrão para ESP32** (`firmware/biblioteca-cria/`): conecta no Wi-Fi, reconecta sozinha, formata a medição, publica e guarda as leituras enquanto a rede ou o servidor estiverem fora.
3. **O catálogo de tópicos** ([`mqtt/catalogo-topicos.md`](mqtt/catalogo-topicos.md)): o endereço e o formato de cada mensagem.

Dois projetos-teste validam a plataforma:

1. **Monitor de qualidade do ar** da sala do Espaço CRIA.
2. **Bancada hidropônica NFT** de 25 posições, com oito grandezas medidas.

## Arquitetura

```
[sensores] -> [ESP32 + biblioteca-cria] -> Wi-Fi -> [Mosquitto] -> [servidor + InfluxDB] -> [painel web]
[sensores] -> [Arduino Uno] -> USB -> [gateway] -> HTTP ------------------^
```

| Camada | Tecnologia | Pasta |
| --- | --- | --- |
| Nós de medição | ESP32 (C++/Arduino), ADS1115 de 16 bits para pH e condutividade | `firmware/` |
| Placas Arduino legadas | Arduino Uno pela USB; gateway em Python que envia as leituras ao servidor por HTTP, com a senha do projeto | `gateway/` |
| Transporte | MQTT com Eclipse Mosquitto, senha e ACL por projeto | `mqtt/` |
| Servidor e banco | Node.js (Fastify + Socket.IO) e InfluxDB 2 | `servidor/src/` |
| Painel web | HTML, CSS e JavaScript | `servidor/painel/` |
| Hora certa | chrony como servidor NTP da rede local | `servidor/base/` |

Toda a plataforma roda na rede local da escola, sem internet e sem serviço pago. Por isso o servidor também fornece a hora certa aos nós (NTP local).

## Mais sobre a instalação

O roteiro do início desta página cobre a instalação no Linux, do servidor ao primeiro sensor. Para ir além:

- [`servidor/base/README.md`](servidor/base/README.md): o que o instalador faz, o autoteste, o nó simulado e os comandos de manutenção.
- [`servidor/README.md`](servidor/README.md): o servidor da telemetria, as rotas e as variáveis do `.env`.
- [Tutorial telemetria-cria: guia completo](tutoriais/02-guia-completo.md) (também em [HTML](tutoriais/02-guia-completo.html) e [PDF](tutoriais/02-guia-completo.pdf)): cada tecnologia da plataforma, a instalação no Windows e no Linux, o servidor, o painel e um nó com DS18B20, pela USB e pelo Wi-Fi.

## Tópicos e mensagens

O endereço de cada medição segue o padrão `cria/{projeto}/{no}/{grandeza}`, por exemplo `cria/horta/no1/ph`. Cada leitura é uma linha em JSON:

```json
{"valor": 6.12, "unidade": "pH", "seq": 1834, "boot": 7, "t": 1792345678123}
```

O `seq` e o `boot` permitem medir a perda de pacotes; o `t`, em milissegundos, permite medir a latência. Decisões técnicas como essa ficam registradas em `decisoes/`, com data, motivo e o que se perde com a escolha. As regras completas, os projetos registrados e as grandezas de cada um estão no [catálogo de tópicos](mqtt/catalogo-topicos.md).

## Critérios de aceitação

A plataforma só é considerada entregue quando passa nos seis critérios do plano de trabalho:

| Critério | Exigência |
| --- | --- |
| Perda de pacotes | menos de 1% em 24 h de operação contínua |
| Latência | menos de 2 s entre a leitura no nó e o painel, publicando a cada 10 s |
| Exatidão do pH | ±0,2 frente a tampão de verificação não usado na calibração |
| Exatidão da condutividade | ±5% frente a solução-padrão de verificação |
| Disponibilidade do servidor | pelo menos 95% do período de teste, com no-break |
| Reuso | uma pessoa de fora da equipe coloca um sensor novo publicando em até 30 min, usando apenas a biblioteca-padrão e o catálogo, sem reconfigurar o servidor (no projeto `teste`) |

Os resultados vão para `validacao/relatorio-validacao.md`.

## Estrutura do repositório

```
telemetria-cria/
├── README.md
├── LICENSE                    MIT: todo o código
├── LICENSE-DOCS               CC BY 4.0: textos, dados, vídeos e modelos 3D
├── firmware/                  código das placas: nós ESP32 e placas USB (C++/Arduino)
│   ├── biblioteca-cria/       a biblioteca-padrão reutilizável (CriaTelemetria)
│   ├── no-ar/                 o nó do monitor de qualidade do ar
│   ├── horta-no1/             o nó da solução nutritiva: pH, condutividade, vazão, pressão, nível e proteção da bomba
│   ├── horta-no2/             o nó do ambiente da bancada: umidade e iluminância
│   ├── horta-no3-camera/      a câmera da horta (ESP32-CAM), fotos para o time-lapse
│   ├── arduino-usb/           placa sem rede, ligada ao gateway pela USB (Uno ou ESP32)
│   └── credenciais.exemplo.h  modelo sem senha, para copiar
├── gateway/                   ponte USB -> HTTP das placas Arduino legadas (Python; veja gateway/README.md)
├── servidor/                  Node.js + Fastify + Socket.IO (veja servidor/README.md)
│   ├── base/                  instalador do Mosquitto, do chrony e do InfluxDB; backup/ do banco
│   ├── ferramentas/           nó simulado e, depois, os scripts de validação
│   ├── src/                   o servidor: assinatura MQTT, banco, rotas, CSV
│   ├── painel/                a interface web
│   └── test/                  testes automáticos (npm test)
├── mqtt/
│   ├── catalogo-topicos.md    endereços e formato das mensagens
│   ├── mosquitto.exemplo.conf configuração do broker, sem senhas
│   └── acl                    quem pode publicar onde
├── modelos-3d/                arquivos STL dos abrigos e suportes
├── calibracao/                ferramenta de calibração pela USB, pontos e relatório de calibração
├── validacao/                 roteiro do teste de aceitação, evidências e relatório dos seis critérios
├── decisoes/                  uma decisão técnica por arquivo: data, o quê, por quê, o que se perde
├── tutoriais/                 passo a passo para quem vai usar ou replicar; o 02 é o guia completo (md, html e pdf)
└── caderno/                   o caderno digital do dia a dia
    └── fotos/
```

## Plano de desenvolvimento

As etapas reorganizam o cronograma do estudante (versão de 31/08/2026) a partir do que havia no repositório em 18/10/2026: o servidor base, previsto para setembro, e o nó de ar, previsto para 19 a 25/10, foram deslocados. A calibração, o teste de aceitação e a publicação mantêm as datas do cronograma. O servidor, o painel e os scripts de validação são escritos com um nó simulado, sem esperar a chegada das placas.

| Etapa | Período | Frente | O que fica pronto |
| --- | --- | --- | --- |
| 0. Alinhar o repositório | 19 a 25/10 | Coordenação | Estrutura de pastas, licenças e catálogo de tópicos v0 |
| 1. Servidor base e nó simulado | 19/10 a 01/11 | Servidor e painel | Mosquitto com senha e ACL, InfluxDB e NTP local recebendo o nó simulado |
| 2. Servidor e painel | 26/10 a 08/11 | Servidor e painel | Gráfico ao vivo com menos de 2 s de atraso, estado dos nós, exportação em CSV e rota HTTP |
| 3. biblioteca-cria v0.1 e nó de ar | 26/10 a 08/11 | Firmware e nós | Exemplo que compila; nó de ar publicando sem intervenção |
| 4. Gateway das placas Arduino | quando houver folga | Firmware e nós | Arduino Uno enviando ao servidor pela USB |
| 5. Nó da horta e calibração | 09 a 22/11 | Firmware; instrumentação e horta | Oito grandezas no painel; relatório de calibração |
| 6. Integração e ensaios | 23 a 29/11 | Servidor e painel; todas | Os dois projetos no mesmo painel; scripts de perda, latência e disponibilidade; ensaios preliminares com os nós reais |
| 7. Teste de aceitação | 07 a 13/12 | Todas | Relatório de validação com os seis critérios |
| 8. Publicação e transferência | 14 a 18/12 | Documentação e mídia | Repositório público e versão 1.0; quatro vídeos publicados; oficina interna de transferência, que repete o ensaio do critério de reuso |

## Senhas e credenciais

Nunca versione senha, chave de Wi-Fi ou token. O repositório será público, e senha enviada ao GitHub deve ser considerada comprometida no mesmo instante.

- **Firmware:** copie `firmware/credenciais.exemplo.h` para a pasta do seu sketch com o nome `credenciais.h` e preencha. O `credenciais.h` está no `.gitignore`.
- **Servidor, nó simulado e gateway:** usam o `.env` da raiz, criado a partir do `.env.example`. No servidor, o instalador cria o `.env` e grava nele as senhas e o token. O `.env` também está no `.gitignore`.

## Como contribuir

Este repositório é de todos os participantes do projeto. Para preparar o computador, siga o tutorial [Conta no GitHub e Git no terminal](tutoriais/00-conta-github-e-git.md). Combinados:

- Cada pessoa trabalha em um **branch** próprio e abre um **pull request** para o `main`.
- Commits com mensagem curta em português, descrevendo o que mudou.
- Código comentado em português, nomes de variáveis claros.
- Uma issue por problema, com título específico.
- Antes de abrir o pull request, teste o que mudou e diga no texto como testou.

O fluxo com Git é o tema da **Oficina 1** do plano de formação.

## Hardware de referência

- **ESP32 DevKit V1, 30 pinos**, nos nós. Os pinos GPIO 21 e 22 ficam reservados ao barramento I2C. O ADC2 não funciona com o Wi-Fi ligado.
- **Placas Arduino Uno R3** legadas, ligadas ao gateway pela USB.
- **ESP32-CAM** para o registro em time-lapse da horta.
- **ADS1115** (I2C) para as leituras de pH e condutividade.
- **RTC DS3231** no nó `horta/no1`: fornece a hora quando o nó reinicia sem acesso ao NTP do servidor.
- Monitor de ar: MQ-2 e MQ-135 (com divisor de tensão na saída, porque são alimentados em 5 V) e MH-Z19B (CO₂).
- Horta: módulo de pH PH-4502C com eletrodo, sensor de condutividade, DS18B20, sensor de vazão YF-S201, sensor de pressão de água, sensor de nível por boia, DHT22 e BH1750.

## Licenças

- Código (`firmware/`, `servidor/`, `gateway/` e scripts): **MIT**, no arquivo [`LICENSE`](LICENSE).
- Textos, tutoriais, dados, vídeos e modelos 3D: **Creative Commons CC BY 4.0**, no arquivo [`LICENSE-DOCS`](LICENSE-DOCS).

## Repositórios relacionados

Os dois são de acesso restrito à equipe.

- [mythos-fomento](https://github.com/ErlyAquino/mythos-fomento): proposta, edital, plano de oficinas e documentos administrativos do projeto.
- [arduino-esp32-sensores](https://github.com/ErlyAquino/arduino-esp32-sensores): experimentos anteriores com sensores, notebooks e esquemas Fritzing.
