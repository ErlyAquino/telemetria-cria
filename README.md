# Rede de Telemetria do Espaço CRIA

Software da **Rede de telemetria do Espaço CRIA**: uma plataforma aberta de monitoramento para projetos de IoT, desenvolvida por professor e estudantes da **ETE Epitácio Pessoa** (Cabo de Santo Agostinho, PE).

Projeto aprovado no **Edital nº 19/2026-FACEPE (Espaços CRIA)**, processo ARC-0645-1.03/26, com vigência de 01/07 a 31/12/2026. Coordenação: Erly José da Costa Aquino.

## Instalação passo a passo

Do computador vazio até o primeiro sensor aparecendo no painel. Este passo a passo vale para o **Linux Mint 22** e para o **Ubuntu a partir do 22.04**, com internet durante a instalação.

Ao passar o mouse sobre uma caixa de comando, aparece no canto direito um botão que **copia o comando**: copie, cole no terminal com <kbd>Ctrl</kbd> + <kbd>Shift</kbd> + <kbd>V</kbd> e aperte <kbd>Enter</kbd>. Rode um comando de cada vez, na ordem, e só passe ao seguinte quando o anterior terminar. Algumas caixas não são comandos: mostram o que o terminal responde, ou um texto para colar em outro programa. A frase antes de cada caixa diz qual é o caso.

Três palavras aparecem muito: **nó** é cada plaquinha com sensor que envia medidas pelo Wi-Fi; **painel** é a página, aberta no navegador, que mostra as medidas; **broker** é o programa que recebe as mensagens dos nós (aqui, o Mosquitto).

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

Este passo a passo saiu do roteiro do vídeo de instalação, que traz mais explicações: em [PDF](tutoriais/roteiro-video-novo-no/roteiro.pdf) ou [aqui no GitHub](tutoriais/roteiro-video-novo-no/roteiro.md). Os mesmos comandos, um por linha e na ordem das cenas do vídeo, estão em [`comandos.txt`](tutoriais/roteiro-video-novo-no/comandos.txt). Para Windows e para entender cada tecnologia, veja o [guia completo](tutoriais/02-guia-completo.md).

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

**1.3 Baixe o projeto** para a sua pasta pessoal, que é a pasta do seu usuário; o terminal a escreve como `~`. São cerca de 20 MB: leva menos de um minuto, ou alguns minutos numa internet lenta. Enquanto baixa, o terminal mostra porcentagens subindo. O download acabou quando voltar a aparecer, embaixo, a linha que termina em `$`, à espera do próximo comando. **Não feche o terminal nem rode outro comando antes disso.**

```bash
cd ~ && git clone --depth 1 https://github.com/ErlyAquino/telemetria-cria.git
```

Se o git responder que a pasta `telemetria-cria` já existe (`already exists`), ela foi baixada antes: siga para a conferência.

**Confira se o download terminou.** Este comando procura o instalador dentro da pasta baixada:

```bash
ls ~/telemetria-cria/servidor/base/instalar.sh
```

A resposta certa é uma linha só, parecida com esta. Não é para colar:

```text
/home/SEU_USUARIO/telemetria-cria/servidor/base/instalar.sh
```

Apareceu? Siga para o passo 1.4.

<details>
<summary><b>Só se a resposta terminar em <code>Arquivo ou diretório inexistente</code></b> (ou <code>No such file or directory</code>)</summary>

O download não terminou. Veja o que o `git clone` respondeu: se foi `Could not resolve host`, o computador está sem internet; se foi `Comando 'git' não encontrado`, refaça o passo 1.1.

Depois, apague a pasta incompleta com o comando abaixo, copiado e colado, sem mudar nada, e rode de novo os dois comandos deste passo. Use este comando só aqui, antes de rodar o instalador: depois do passo 1.4, ele apagaria também as senhas guardadas.

```bash
rm -rf ~/telemetria-cria
```

</details>

**1.4 Rode o instalador.** Ele instala e configura os três programas do servidor: o Mosquitto (recebe as mensagens dos nós), o chrony (dá a hora certa) e o InfluxDB (guarda as medidas). Antes, escolha e anote num papel **cinco senhas**, só com números e letras sem acento: uma para o usuário `servidor`, uma para cada grupo de nós, que o sistema chama de projeto (`ar`, `horta` e `teste`), e uma, de pelo menos 8 caracteres, para o administrador do banco de dados.

```bash
sudo bash ~/telemetria-cria/servidor/base/instalar.sh
```

O comando funciona em qualquer pasta. O que ele pergunta, na ordem:

1. Se a primeira pergunta for `[sudo] senha para ...`, é a senha do computador, não uma das cinco.
2. As quatro primeiras senhas aparecem assim: `Senha para o usuário MQTT 'servidor':` e, em seguida, `Repita a senha:`. Depois vêm `ar`, `horta` e `teste`. Nada aparece enquanto elas são digitadas.
3. `Usuário administrador do InfluxDB [admin]:` não é senha: só aperte <kbd>Enter</kbd>, para aceitar `admin`.
4. A quinta senha: `Senha para o administrador do InfluxDB:` e `Repita a senha:`.

Guarde o papel: só as senhas do `servidor` e do `teste` ficam salvas no computador.

> **Atenção ao disco do banco.** O banco de dados fica no disco em que o projeto está e cresce a cada medida. Se esse disco encher, o banco para de gravar e as medidas se perdem, mesmo com o painel aberto. Antes de instalar, veja quanto há livre (coluna `Disp.` ou `Avail`):
>
> ```bash
> df -h ~/telemetria-cria
> ```
>
> Deixe folga: o mesmo disco pode receber o que outros programas baixam, e só o software Arduino do passo 4 ocupa cerca de 10 GB da pasta pessoal. No fim, o instalador mostra a pasta do banco e o espaço livre nela, e avisa se houver menos de 2 GB. Se a pasta do projeto estiver num disco diferente do disco do sistema, ele cria ao lado dela a pasta `telemetria-cria-dados` e põe o banco ali: não a apague. O que fazer se o disco encher está em [Se algo der errado](#se-algo-der-errado).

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

**1.6 Baixe as bibliotecas do painel.** Os avisos de `vulnerabilities` e de versão nova do npm, no fim, podem ser ignorados.

```bash
cd ~/telemetria-cria/servidor && npm install
```

**1.7 Reinicie o computador**, para a permissão do cabo USB valer. Depois, abra o terminal de novo.

### 2. Configurar

Não há arquivo para editar: o instalador já guardou no arquivo `.env` as senhas que o painel usa. Faltam duas conferências.

**2.1 Descubra o endereço do servidor na rede.** É um número parecido com `192.168.0.10`; se aparecer mais de um, vale o que começa com `192.168.`. Anote: ele vai no navegador e no programa da placa. Para ele não mudar depois de um reinício, veja o tutorial [Fixar o IP de um computador da rede](tutoriais/03-fixar-o-ip.md).

```bash
hostname -I
```

**2.2 Veja se o firewall, a "portaria" do computador, está ligado.**

```bash
sudo ufw status
```

Se a resposta for `Estado: inativo` (ou `Status: inactive`), não há nada a fazer. Se for `Estado: ativo` (ou `Status: active`), libere a entrada do painel:

```bash
sudo ufw allow 3000/tcp
```

### 3. Ligar e testar

**3.1 Confira os três programas do servidor.** A resposta precisa ser `active` (ativo), três vezes. Se alguma linha disser outra coisa, rode o instalador de novo (passo 1.4): ele mantém o que já foi feito.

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

**3.3 Teste com um nó de mentira.** Abra outra aba do terminal com <kbd>Ctrl</kbd> + <kbd>Shift</kbd> + <kbd>T</kbd> e ligue o simulador, que envia uma temperatura inventada a cada 2 segundos:

```bash
cd ~/telemetria-cria/servidor && npm run simulador -- --intervalo 2
```

**3.4 Abra o painel no navegador**, em qualquer computador ou celular da mesma rede. Troque o número pelo endereço do passo 2.1:

```text
http://192.168.0.10:3000
```

O cartão `teste/no1` aparece on-line, com o gráfico andando. Para desligar o simulador, volte à aba dele e aperte <kbd>Ctrl</kbd> + <kbd>C</kbd>.

### 4. Conectar o primeiro sensor

O exemplo é um ESP32 que mede a tensão de um potenciômetro. Material: placa ESP32 DevKit V1, cabo USB de dados, protoboard, potenciômetro de 10 kΩ e 5 fios: 3 macho-fêmea (laranja, preto e amarelo) e 2 macho-macho curtos (laranja e preto). A placa usa Wi-Fi de 2,4 GHz e precisa estar na mesma rede do servidor.

**4.1 Baixe o software Arduino** (Arduino IDE) em [arduino.cc/en/software](https://www.arduino.cc/en/software), no formato **AppImage 64 bits** para Linux. O arquivo vai para a pasta Downloads. Espere o download terminar e confira:

```bash
ls -lh ~/Downloads/arduino-ide_*_Linux_64bit.AppImage
```

A resposta certa é uma linha só, com cerca de 200 MB (aparece como `196M` ou valor próximo). Se aparecer `Arquivo ou diretório inexistente`, o download não terminou ou foi salvo em outra pasta.

**4.2 Copie a biblioteca da rede** para a pasta onde o software Arduino procura bibliotecas. Use a aba do terminal que ficou livre. Repita este comando sempre que o projeto for atualizado:

```bash
mkdir -p ~/Arduino/libraries && cp -rT ~/telemetria-cria/firmware/biblioteca-cria ~/Arduino/libraries/CriaTelemetria
```

**4.3 Abra o software Arduino.** Essa aba do terminal fica ocupada enquanto ele estiver aberto.

```bash
chmod +x ~/Downloads/arduino-ide_*_Linux_64bit.AppImage && ~/Downloads/arduino-ide_*_Linux_64bit.AppImage
```

**4.4 Faça três ajustes dentro do software Arduino:**

1. Em **Arquivo → Preferências**, no campo **URLs do Gerenciador de Placas Adicionais**, cole este endereço e clique em **OK**:

   ```text
   https://espressif.github.io/arduino-esp32/package_esp32_index.json
   ```

2. Em **Ferramentas → Placa → Gerenciador de Placas**, procure **esp32**, da Espressif Systems. O programa oferece a versão mais nova: troque, no seletor de versão, para a **3.3.12**, com a qual o projeto foi testado, e clique em **Instalar**. Demora alguns minutos.
3. Em **Ferramentas → Gerenciar bibliotecas**, procure **PubSubClient** e instale a que tem exatamente esse nome, de Nick O'Leary (não é a PubSubClient3).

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

**4.6 Abra o programa.** No software Arduino, em **Arquivo → Abrir**, escolha `no-potenciometro.ino`. Ele está na sua pasta pessoal, dentro de `telemetria-cria/tutoriais/roteiro-video-novo-no/no-potenciometro`. Ele abre numa janela nova: feche a janela vazia.

**4.7 Crie a guia das credenciais.** Clique no botão **⋯**, à direita das guias, escolha **Nova Guia**, dê o nome `credenciais.h` e cole estas seis linhas:

```cpp
#define WIFI_SSID    "nome-do-wifi"
#define WIFI_SENHA   "senha-do-wifi"
#define MQTT_HOST    "192.168.0.10"
#define MQTT_PORTA   1883
#define MQTT_USUARIO "teste"
#define MQTT_SENHA   "senha-do-projeto"
```

Troque quatro valores, sempre entre as aspas: o nome e a senha do Wi-Fi, o endereço do servidor (passo 2.1) e a senha do projeto `teste` (passo 1.4). Na primeira guia, a linha `CriaNo no("teste", "no14");` traz o número do nó: serve qualquer número de 1 a 9999 que ainda não esteja no painel, sem zero na frente (`no7`, não `no07`).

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

A primeira linha que a placa escreve, `sem Wi-Fi: conectando`, é normal. A hora pode levar até meio minuto para chegar; antes dela, nada é medido. O número depois de `"valor"` é a tensão; a placa escreve com ponto no lugar da vírgula: `1.652` é 1,652 V.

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
| O passo 1.4 responde `Arquivo ou diretório inexistente` | A pasta do projeto não está na sua pasta pessoal: o download não terminou ou foi feito em outro lugar. Refaça o passo 1.3, que confere isso |
| O autoteste do instalador mostra `FALHA` | Rode o instalador de novo (passo 1.4): ele mantém o que já foi feito e refaz o teste. Se continuar, veja o motivo com `sudo journalctl -u mosquitto -n 50` |
| `Comando 'nvm'`, `'npm'` ou `'node' não encontrado` | Não instale pelo `apt`, que traz uma versão antiga. Feche o terminal e abra outro; se continuar, repita os três comandos do passo 1.5 |
| O `npm start` diz `Falta MQTT_SENHA no .env` | O instalador não terminou: rode-o de novo. Se a mensagem continuar, veja [`servidor/base/README.md`](servidor/base/README.md) |
| O `npm start` termina com `EADDRINUSE` | Já existe um painel ligado, em outra janela ou como serviço |
| O instalador para com outro erro | Espere um minuto e rode de novo (passo 1.4): logo depois de ligar, o próprio sistema pode estar instalando atualizações |
| O painel abre, mas os gráficos param de receber pontos e `http://localhost:3000/saude` mostra `"ok":false` | O disco do banco pode ter enchido: `df -h` mostra `100%` na coluna `Uso%`. Veja as saídas logo abaixo desta tabela |
| O painel abre no servidor, mas não no celular | O celular está em outro Wi-Fi, ou o firewall está ativo e a porta 3000 não foi liberada (passo 2.2) |

**Se o disco do banco encher.** O servidor guarda as medidas na memória por até 2 h; o que esperar mais do que isso se perde. Faça os passos 1 e 2, nessa ordem; o 3 é para quem tem outro disco:

1. **Libere espaço.** O comando abaixo mostra o que mais ocupa a pasta pessoal. Costuma pesar o que os programas baixam (`~/.arduino15`, `~/.cache`, `~/.npm`), e não o banco.

   ```bash
   du -xsh ~/.[!.]* ~/* 2>/dev/null | sort -rh | head
   ```

2. **Religue o banco e faça um backup em seguida.** Depois de várias falhas seguidas, o sistema desiste de reiniciar o banco sozinho. O backup vem logo depois, antes de qualquer outro reinício: o disco cheio pode estragar um arquivo interno do banco, e sem o backup as medidas gravadas depois de religar somem no reinício seguinte. Foi assim que perdemos 2 h 26 min de medidas em 09/12/2026.

   ```bash
   sudo systemctl reset-failed influxdb && sudo systemctl start influxdb
   sudo influx backup ~/copia-do-banco-$(date +%F)
   ```

3. **Mude o banco para um disco maior**, se o computador tiver outro. Troque `/caminho/do/disco` pela pasta onde esse disco aparece; o banco vai para `influxdb`, dentro dela. O script faz um backup antes de parar o banco e só o tira do lugar antigo depois de conferir a cópia:

   ```bash
   sudo bash ~/telemetria-cria/servidor/base/pasta-de-dados.sh --dados /caminho/do/disco
   ```

Para conferir, `curl -s http://localhost:3000/saude` precisa mostrar `"gravacaoEmDia":true`. Os detalhes e o caso que motivou este aviso estão em [`servidor/base/README.md`](servidor/base/README.md#onde-ficam-os-dados).

</details>

<details>
<summary><b>No software Arduino</b></summary>

| O que acontece | O que conferir |
| --- | --- |
| O comando que abre o software Arduino responde `Arquivo ou diretório inexistente`, ou não acontece nada | O download não terminou, foi salvo fora da pasta Downloads ou tem `(1)` no nome. Confira com `ls -lh ~/Downloads/arduino-ide*`: precisa haver um arquivo só, de cerca de 200 MB, terminado em `Linux_64bit.AppImage`. Se houver dois, apague o mais antigo |
| O software Arduino não abre e mostra um erro | Acrescente `--no-sandbox` no fim do comando que o abre. No Ubuntu, instale antes um componente: `sudo apt install -y libfuse2t64` (no 22.04, `sudo apt install -y libfuse2`) |
| Os menus estão em inglês | Em **File → Preferences**, troque **Language** para português e reinicie o programa |
| Nenhuma porta aparece no menu **Ferramentas** | O cabo USB é só de carga: troque por um de dados. O comando `ls /dev/ttyUSB*` mostra se o computador enxerga a placa |
| O envio falha com `Permission denied` | Faltou reiniciar o computador depois do passo 1.2. O comando `groups` precisa mostrar `dialout` |
| O envio falha dizendo que a porta está ocupada (`busy`) | O Monitor Serial de outra janela está usando a porta: feche-o |
| Erro `Falta o credenciais.h` | A guia nova não se chama exatamente `credenciais.h` |
| Erro `CriaTelemetria.h: No such file or directory` | A biblioteca da rede não foi copiada (passo 4.2) |
| Erro `PubSubClient.h: No such file or directory` | Faltou instalar a biblioteca PubSubClient (passo 4.4, ajuste 3) |

</details>

<details>
<summary><b>No Monitor Serial e no painel</b></summary>

Os avisos da placa saem no máximo um a cada meio minuto: espere um pouco antes de concluir.

| O que acontece | O que conferir |
| --- | --- |
| `rede não encontrada` | O nome do Wi-Fi está escrito diferente, ou a rede é só de 5 GHz |
| `o ponto de acesso recusou a conexão`, ou `sem Wi-Fi: conectando` repetindo sem parar | A senha do Wi-Fi está errada, ou o sinal está fraco |
| `usuário ou senha recusados` | A senha do projeto `teste` está errada |
| `servidor não respondeu` | O endereço do servidor está errado, o servidor está desligado ou o endereço dele mudou: confira com `hostname -I` e fixe o endereço ([tutorial](tutoriais/03-fixar-o-ip.md)) |
| `esperando a hora do servidor` | A placa pede a hora ao endereço do servidor. Confira primeiro se o `MQTT_HOST` é o endereço que o `hostname -I` mostra no servidor; depois, o relógio dele, com `systemctl is-active chrony` |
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

O passo a passo do início desta página cobre a instalação no Linux, do servidor ao primeiro sensor. Para ir além:

- [Fixar o IP de um computador da rede](tutoriais/03-fixar-o-ip.md) (também em [PDF](tutoriais/03-fixar-o-ip.pdf)): como fazer o servidor ter sempre o mesmo endereço, pelo roteador ou no próprio computador.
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
├── validacao/                 roteiro do teste de aceitação; os dados e relatórios gerados ficam só no computador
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
