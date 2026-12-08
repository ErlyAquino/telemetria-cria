---
title: "Roteiro de vídeo: do servidor ao primeiro sensor"
subtitle: "Rede de Telemetria do Espaço CRIA: instalar o servidor no Linux Mint, configurar, ligar, testar e conectar um ESP32 com potenciômetro"
author: "ETE Epitácio Pessoa · projeto FACEPE ARC-0645"
date: "Versão de 08/12/2026, revisada"
---

<p align="center" class="logos">
  <img src="../imagens/logos/cria.png" alt="Espaço CRIA" height="46" style="height: 46px">
  &nbsp;&nbsp;
  <img src="../imagens/logos/ete.png" alt="ETE Epitácio Pessoa" height="46" style="height: 46px">
  &nbsp;&nbsp;
  <img src="../imagens/logos/nct.png" alt="NCT: Núcleo de Estudos em Ciências e Tecnologia" height="46" style="height: 46px">
  &nbsp;&nbsp;
  <img src="../imagens/logos/facepe.png" alt="FACEPE: Fundação de Amparo à Ciência e Tecnologia do Estado de Pernambuco" height="46" style="height: 46px">
  &nbsp;&nbsp;
  <img src="../../logos/logo-see-pe-fundo-branco.png" alt="Governo de Pernambuco: Secretaria de Educação" height="36" style="height: 36px">
</p>

<style>
/* Ajustes só deste roteiro, para a impressão em PDF. */
:not(pre) > code { white-space: nowrap; }
@media print {
  nav#TOC { font-size: 0.82em; line-height: 1.3; }
  p:has(+ pre), p:has(+ table), p:has(+ ul), p:has(+ ol), p:has(+ figure) { break-after: avoid; }
  blockquote { break-before: avoid; }
  code { padding: 0 2px; }
  figure img { max-width: 78%; }
}
</style>

**Duração:** 8 minutos, com edição. A fala tem 818 palavras, cerca de 6 minutos. O vídeo só cabe em 8 minutos se os comandos forem colados do arquivo `comandos.txt`, as esperas forem pausadas e a montagem for acelerada na edição. Digitando tudo ao vivo, passa de 10 minutos.

**Para quem é:** alunos e professores que nunca instalaram um servidor nem programaram uma placa.

**Como ler este roteiro:** cada cena diz onde fazer, o que digitar, o que aparece e o que falar. As caixas amarelas, que começam com **Fala**, são o texto da narração. Elas estão escritas do jeito que se fala: "três vê três" é o pino `3V3`, "dois pontos, três mil" é `:3000`.

**Nos comandos e nos nomes de arquivo não há acento nem cedilha:** `saude`, `tensao` e `no14` estão escritos assim de propósito.

| Parte | O que acontece | Tempo |
| --- | --- | --- |
| Abertura | O que vamos montar | 0:00&nbsp;a&nbsp;0:20 |
| 1. Instalar | Baixar o projeto, rodar o instalador, instalar o Node.js e reiniciar | 0:20&nbsp;a&nbsp;2:25 |
| 2. Configurar | Ver o endereço do servidor e o firewall | 2:25&nbsp;a&nbsp;3:00 |
| 3. Ligar e testar | Ligar o painel e testar com um nó de mentira | 3:00&nbsp;a&nbsp;4:15 |
| 4. O primeiro sensor | Preparar o software Arduino, montar o circuito e enviar o programa | 4:15&nbsp;a&nbsp;7:40 |
| Fecho | O resultado | 7:40&nbsp;a&nbsp;8:00 |

## Palavras novas

| Palavra | O que quer dizer |
| --- | --- |
| **Servidor** | O computador que recebe e guarda as medidas de todos os sensores |
| **Painel** | A página que mostra as medidas, aberta no navegador. O programa que faz essa página funcionar é ligado com `npm start` |
| **Nó** | Uma plaquinha com sensor que envia medidas pelo Wi-Fi. Cada nó tem um número |
| **ESP32** | A plaquinha usada no nó. Ela já tem Wi-Fi |
| **Potenciômetro** | Um botão de girar, com três pinos. Conforme o giro, a tensão no pino do meio sobe ou desce |
| **Tensão** | A "força" da eletricidade, medida em volts (V). Uma pilha tem 1,5 V |
| **Terminal** | A janela onde se digitam comandos. No Linux Mint, abre com `Ctrl` + `Alt` + `T` |
| **`sudo`** | Palavra que vai na frente de um comando para ele rodar como administrador. Pede a senha que você usa para entrar no computador |
| **Biblioteca** | Um pacote de código pronto, que um programa usa para não ter de fazer tudo do zero |
| **Endereço do servidor** | O número que identifica o servidor na rede, parecido com `192.168.0.10` |
| **Broker** | O programa que recebe as mensagens dos nós e as entrega ao painel. Aqui é o Mosquitto |

## Material

- Um computador com **Linux Mint 22**, onde o projeto ainda não foi instalado
- Um roteador Wi-Fi de 2,4 GHz **com internet**, que fará a rede da telemetria. O computador fica ligado a ele do começo ao fim
- Placa ESP32 DevKit V1 e cabo USB de dados
- Protoboard (a placa branca cheia de furos)
- Potenciômetro de 10 kΩ
- 5 fios: 3 **macho-fêmea** (laranja, preto e amarelo), para sair dos pinos da placa, e 2 **macho-macho** curtos (laranja e preto)

O roteiro usa **um computador só** para o servidor, o software Arduino e a gravação.

## Antes de gravar

1. **Confirme que a pasta deste roteiro está no GitHub.** O vídeo baixa o projeto do ramo `main`. Abra o GitHub e veja se existe `tutoriais/roteiro-video-novo-no/no-potenciometro`. Se não existir, o programa da cena 10 não virá no download.
2. **Use um computador em que o projeto nunca foi instalado.** No servidor da escola a instalação já foi feita. Máquina virtual só serve com a rede em modo ponte (*bridge*) e a USB da placa repassada; no modo padrão, a placa e o celular não alcançam o servidor.
3. **Ligue o computador ao roteador da telemetria**, com internet, e deixe assim até o fim. Se a rede mudar no meio, o endereço do servidor muda.
4. **Escolha as senhas e anote num papel**, fora da câmera. O instalador pede cinco, cada uma duas vezes:

   | Senha | Para quê |
   | --- | --- |
   | Usuário `servidor` | Para o programa do painel entrar na rede de mensagens |
   | `ar`, `horta` e `teste` | Uma para cada projeto (grupo de nós). Os nós do vídeo usam a do `teste` |
   | Administrador do banco de dados | Para entrar no banco. Pelo menos 8 caracteres |

   Use só letras sem acento e números. Guarde o papel: só as senhas do `servidor` e do `teste` ficam salvas no computador.

5. **Instale o OBS**, que não entra no vídeo:

   ```
   sudo apt install -y obs-studio
   ```

6. **Tenha em mãos** o nome e a senha do Wi-Fi da telemetria.

## Gravar a tela com o OBS

| Ajuste | Valor |
| --- | --- |
| Resolução e quadros | 1920 × 1080, 30 quadros por segundo |
| Formato do arquivo | MKV. No fim, o menu **Arquivo** tem a opção de converter as gravações para MP4 |
| Visão "Tela" | Fonte **Captura de tela** |
| Visão "Bancada" | Fonte **Dispositivo de captura de vídeo**: câmera ou celular apontado para a protoboard |
| Visão "Painel com bancada" | **Captura de tela**, com a câmera pequena num canto |
| Atalhos de teclado | Nas **Configurações** do OBS, na parte de atalhos, defina teclas para pausar, continuar e trocar de visão. Com um monitor só, clicar no OBS faz a janela dele aparecer na gravação |
| Letra do terminal | Tamanho 16 ou maior |
| Navegador e software Arduino | Zoom de 125% (`Ctrl` e `+`) |

As três "visões" são o que o OBS chama de **cenas**. Aqui elas têm outro nome para não confundir com as cenas do roteiro.

- **São dois arquivos de gravação.** A parte 1 termina reiniciando o computador. Pare a gravação antes de reiniciar e comece um arquivo novo na parte 2.
- **Pause nas esperas.** Levam minutos: o `git clone` (mais de 300 MB, por causa das fotos da horta), o instalador, o `nvm install 22`, o `npm install`, o download do software Arduino, a instalação da placa ESP32 e o primeiro envio para a placa. Se o botão de pausa não aparecer, mude a qualidade da gravação nas **Configurações** do OBS, na parte de saída.
- **Cole os comandos.** O arquivo `comandos.txt`, nesta pasta, tem todos os comandos na ordem. Deixe-o aberto fora da área gravada e cole com `Ctrl` + `Shift` + `V`.
- **Senhas fora da tela.** O instalador não mostra as senhas digitadas; por isso, pode ser gravado. A guia `credenciais.h` mostra: grave a cena 10 com valores de exemplo e, com a gravação pausada antes da cena 11, troque pelos de verdade e volte para a primeira guia. Nunca abra o arquivo `.env` durante a gravação.
- **Grave a abertura por último.** A cena 1 mostra o painel funcionando, que só existe no fim.
- **Narre depois, se preferir.** Fazer os comandos em silêncio e gravar a voz por cima, na edição, dá menos erro.

## Abertura

### Cena 1 · O que vamos montar (0:00 a 0:20)

**Onde:** visão "Tela". O painel pronto, com o cartão do nó 14, gravado no fim.

> **Fala:** Este é o painel da Rede de Telemetria do Espaço CRIA. Cada cartão é um nó: uma plaquinha com sensor, enviando medidas pelo Wi-Fi. Neste vídeo vamos montar tudo isso do zero, num computador com Linux Mint: instalar o servidor, configurar, ligar, testar e conectar o primeiro sensor.

## Parte 1 · Instalar o servidor

### Cena 2 · Baixar o projeto (0:20 a 1:00)

**Onde:** o terminal (`Ctrl` + `Alt` + `T`), em tela cheia. Ele abre na sua pasta pessoal.

```
sudo apt update
sudo apt install -y git
sudo usermod -aG dialout $USER
git clone https://github.com/ErlyAquino/telemetria-cria.git
cd telemetria-cria
```

| Comando | O que faz |
| --- | --- |
| `sudo apt update` | Atualiza a lista de programas que o Linux sabe instalar. Pede a senha do computador |
| `sudo apt install -y git` | Instala o Git, o programa que baixa o projeto |
| `sudo usermod -aG dialout $USER` | Deixa o seu usuário conversar com a placa pelo cabo USB. Digite exatamente assim, com `$USER`. Só vale depois de reiniciar o computador, o que será feito na cena 4 |
| `git clone ...` | Baixa o projeto para a pasta `telemetria-cria`. São mais de 300 MB: pause a gravação |
| `cd telemetria-cria` | Entra nessa pasta. Os próximos comandos partem dela |

**Aparece:** na primeira vez, o `sudo` pede a senha. No Linux Mint aparecem asteriscos enquanto ela é digitada: digite e aperte `Enter`.

> **Fala:** Abrimos o terminal com Control, Alt, T. Os comandos que começam com sudo pedem a senha do computador, porque instalar programas é tarefa de administrador. Os dois primeiros comandos instalam o Git, o programa que baixa o projeto. O terceiro libera o cabo USB para o nosso usuário, e só vai valer depois de reiniciar. O quarto baixa o projeto para a pasta telemetria-cria, e o quinto entra nela.

### Cena 3 · Rodar o instalador (1:00 a 1:50)

**Onde:** o mesmo terminal, na pasta `telemetria-cria`. Pause a gravação nas esperas.

```
sudo bash servidor/base/instalar.sh
```

O instalador anuncia cinco etapas:

| Etapa | O que ele faz | O que ele pergunta |
| --- | --- | --- |
| `1/5 Pacotes do sistema` | Instala os programas de base | Nada |
| `2/5 Mosquitto (broker MQTT)` | Configura o programa que recebe as mensagens dos nós e cria as senhas | As senhas de `servidor`, `ar`, `horta` e `teste`, nessa ordem, duas vezes cada uma. Nada aparece enquanto são digitadas |
| `3/5 Hora local (chrony)` | Configura o relógio que dá a hora certa aos nós | Nada |
| `4/5 InfluxDB (banco de séries temporais)` | Instala o banco de dados que guarda as medidas | O usuário administrador (aperte `Enter` para aceitar `admin`) e a senha dele, duas vezes |
| `5/5 Firewall e autoteste` | Confere se tudo funciona | Nada |

**Aparece:** no fim, o autoteste precisa mostrar quatro linhas com `OK`:

```
OK  o servidor recebe o que o projeto 'teste' publica.
OK  o usuário 'teste' não publica fora do próprio projeto.
OK  o broker recusa conexões sem senha.
OK  o InfluxDB responde.
```

Depois de três linhas sobre o relógio, vem `==> Pronto`, com os endereços do computador.

> **Fala:** Agora o instalador do projeto. Com um único comando, ele instala e configura os três ajudantes do servidor: o Mosquitto, que recebe as mensagens dos nós; o chrony, que dá a hora certa; e o InfluxDB, que guarda as medidas. No caminho ele pede as cinco senhas que anotamos, cada uma duas vezes: a do usuário servidor, as dos três projetos e a do banco de dados. No fim, o próprio instalador faz um teste. Quatro linhas com OK: está tudo certo.

### Cena 4 · Instalar o Node.js, as bibliotecas do painel e reiniciar (1:50 a 2:25)

**Onde:** o mesmo terminal, ainda na pasta `telemetria-cria`.

```
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.3/install.sh | bash
source ~/.bashrc
nvm install 22
cd servidor
npm install
```

| Comando | O que faz |
| --- | --- |
| `curl ... \| bash` | Instala o nvm, um instalador de Node.js. É uma linha só: copie e cole |
| `source ~/.bashrc` | Faz o terminal reconhecer o nvm sem precisar fechar e abrir o terminal |
| `nvm install 22` | Instala o Node.js 22, o programa que faz o painel funcionar. No fim mostra a versão, que começa com `v22` |
| `cd servidor` | Entra na pasta do painel |
| `npm install` | Baixa as bibliotecas de que o painel precisa. É feito uma vez; depois, só quando o projeto for atualizado |

**Depois:** pare a gravação e **reinicie o computador** pelo menu do Linux Mint. Ao voltar, abra o OBS e comece o segundo arquivo de gravação.

> **Fala:** O painel precisa de um programa chamado Node JS para funcionar. Instalamos o Node com três comandos. Depois entramos na pasta servidor e rodamos npm install, que baixa as bibliotecas do painel. Isso é feito uma vez só. A instalação acabou: reiniciamos o computador, para a permissão do cabo USB valer.

## Parte 2 · Configurar

### Cena 5 · O endereço do servidor e o firewall (2:25 a 3:00)

**Onde:** um terminal novo (`Ctrl` + `Alt` + `T`), depois de reiniciar.

```
hostname -I
sudo ufw status
```

- **`hostname -I`** mostra o endereço do servidor na rede, um número parecido com `192.168.0.10`. Se aparecer mais de um, vale o que começa com `192.168.`. **Anote:** ele vai no navegador (cena 7) e no programa da placa (cena 10).
- **`sudo ufw status`** mostra se o firewall, a "portaria" do computador, está ligado. No Linux Mint recém-instalado a resposta é `Estado: inativo`, e não há nada a fazer.

**Para mostrar como letreiro, sem digitar:** se a resposta fosse `Estado: ativo`, seria preciso liberar a entrada do painel com `sudo ufw allow 3000/tcp`.

**Não há arquivo para editar.** O instalador já guardou no arquivo `.env`, na pasta do projeto, as senhas que o painel e o simulador usam.

> **Fala:** De volta, falta pouco para configurar, porque o instalador já guardou as senhas no lugar certo. Primeiro, o endereço do servidor na rede: este comando mostra o número. Anote, porque vamos usar duas vezes. Segundo, o firewall, que é a portaria do computador. Aqui ele está inativo, então não há nada a fazer. Se estivesse ativo, liberaríamos a porta três mil, a do painel, com o comando que aparece na tela.

## Parte 3 · Ligar e testar

### Cena 6 · Ligar o painel (3:00 a 3:35)

**Onde:** o mesmo terminal da cena 5.

```
systemctl is-active mosquitto influxdb chrony
cd ~/telemetria-cria/servidor
npm start
```

**Aparece:** o primeiro comando responde `active` três vezes: os três ajudantes ligaram sozinhos com o computador. O `npm start` liga o painel; as três últimas linhas que ele mostra são:

```
InfluxDB: respondendo em http://localhost:8086
Painel: http://localhost:3000  (saúde em /saude)
MQTT: conectado a localhost:1883 como "servidor" (sessão nova)
```

Essa janela fica ocupada. Não feche: fechar a janela desliga o painel. Para desligar de propósito, aperte `Ctrl` + `C`.

> **Fala:** Hora de ligar. O primeiro comando pergunta pelos três ajudantes. A resposta é active, que quer dizer ativo, três vezes: eles ligaram sozinhos com o computador. Depois entramos na pasta servidor e rodamos npm start, que liga o painel. As três últimas linhas dizem que o banco respondeu, o painel abriu e a rede de mensagens conectou. Esta janela fica aberta enquanto o servidor estiver funcionando.

### Cena 7 · Testar com um nó de mentira (3:35 a 4:15)

**Onde:** uma segunda aba do terminal (`Ctrl` + `Shift` + `T`); depois, o navegador do próprio computador.

```
cd ~/telemetria-cria/servidor
npm run simulador -- --intervalo 2
```

O simulador liga um nó de mentira, o `teste/no1`, que envia uma temperatura inventada a cada 2 segundos. Serve para testar o servidor sem nenhuma placa. O terminal mostra uma linha por leitura.

No navegador, digite o endereço anotado na cena 5, seguido de `:3000`:

```
http://192.168.0.10:3000
```

**Aparece:** o cartão `teste/no1`, on-line, com o gráfico andando. O painel também mostra um cartão `teste/no10`, sem medidas: são as fotos da horta da escola, que vêm junto com o projeto.

**Depois:** volte à aba do simulador e aperte `Ctrl` + `C`. O cartão `teste/no1` fica off-line.

> **Fala:** Antes de montar qualquer placa, testamos o servidor. Numa segunda aba do terminal, ligamos o simulador: um nó de mentira, que envia uma temperatura inventada a cada dois segundos. No navegador, digitamos o endereço do servidor, dois pontos, três mil. O cartão do nó um apareceu, com o gráfico andando. O servidor funciona, e o painel abre assim em qualquer celular ou computador da mesma rede. Desligamos o simulador com Control e C.

## Parte 4 · O primeiro sensor

### Cena 8 · Preparar o software Arduino (4:15 a 5:10)

**Passo A · Baixar.** No navegador, abra [arduino.cc/en/software](https://www.arduino.cc/en/software) e baixe o **Arduino IDE** para Linux, no formato **AppImage 64 bits**. O arquivo vai para a pasta Downloads. Pause a gravação durante o download.

**Passo B · Copiar a biblioteca da rede e abrir.** Na segunda aba do terminal, a que ficou livre:

```
cd ~/telemetria-cria/firmware
mkdir -p ~/Arduino/libraries
cp -r biblioteca-cria ~/Arduino/libraries/CriaTelemetria
chmod +x ~/Downloads/arduino-ide_*_Linux_64bit.AppImage
~/Downloads/arduino-ide_*_Linux_64bit.AppImage
```

| Comando | O que faz |
| --- | --- |
| `cd ~/telemetria-cria/firmware` | Entra na pasta dos programas das placas |
| `mkdir -p ~/Arduino/libraries` | Cria a pasta onde o software Arduino procura bibliotecas |
| `cp -r biblioteca-cria ...` | Copia para lá a biblioteca da rede, com o nome `CriaTelemetria` |
| `chmod +x ...` | Dá permissão para o arquivo baixado funcionar como programa. Digite com o `*`, que vale por qualquer número de versão |
| `~/Downloads/arduino-ide...` | Abre o software Arduino. Essa aba do terminal fica ocupada enquanto ele estiver aberto |

**Passo C · Três ajustes dentro do software Arduino.**

1. Em **Arquivo → Preferências**, no campo **URLs do Gerenciador de Placas Adicionais**, cole o endereço abaixo e confirme:

   ```
   https://espressif.github.io/arduino-esp32/package_esp32_index.json
   ```

2. Em **Ferramentas → Placa → Gerenciador de Placas**, procure **esp32**, da Espressif Systems. O programa oferece a versão mais nova: troque, no seletor de versão, para a **3.3.12**, com a qual o projeto foi testado, e clique em **Instalar**. Demora alguns minutos: pause a gravação.
3. Em **Ferramentas → Gerenciar bibliotecas**, procure **PubSubClient**, de Nick O'Leary, e clique em **Instalar**.

> **Fala:** Agora o sensor. O software Arduino é o programa que envia instruções para a placa. Baixamos o arquivo para Linux no site arduino ponto cc. No terminal, copiamos a biblioteca da nossa rede para a pasta do software Arduino, damos permissão ao arquivo baixado e abrimos. Dentro dele, três ajustes: colamos nas preferências o endereço que ensina o software a usar o ESP32; instalamos a placa ESP32, na versão três ponto três ponto doze; e instalamos a biblioteca PubSubClient. Tudo isso é feito uma vez por computador.

### Cena 9 · Montar o circuito (5:10 a 5:50)

**Onde:** as duas figuras, em tela cheia; depois, a visão "Bancada", com a montagem de verdade, acelerada na edição.

Monte nesta ordem, **com a placa desligada do USB**. A protoboard tem duas linhas vermelhas e duas azuis: use as de baixo.

| Ordem | Fio | Sai de | Vai para |
| --- | --- | --- | --- |
| 1 | Laranja | Pino `3V3` da placa: o último do lado direito, embaixo | Linha vermelha de baixo |
| 2 | Preto | Pino `GND` da placa: logo acima do `3V3` | Linha azul de baixo |
| 3 | Sem fio | Potenciômetro | Encaixe os três pinos na protoboard, cada um numa coluna |
| 4 | Preto curto | Furo abaixo do pino da esquerda do potenciômetro, na mesma coluna | Linha azul de baixo |
| 5 | Laranja curto | Furo abaixo do pino da direita, na mesma coluna | Linha vermelha de baixo |
| 6 | Amarelo | Furo abaixo do pino do meio, na mesma coluna | Pino `D34` da placa: o quarto do lado esquerdo, de cima para baixo |

<figure>
<img src="esquemas/saida/01_alimentacao.png" alt="ESP32 ao lado da protoboard, com um fio laranja e um preto até as linhas de baixo">
<figcaption>Figura 1. Passos 1 e 2: o fio laranja leva o 3V3 e o preto leva o GND até as linhas de baixo da protoboard.</figcaption>
</figure>

<figure>
<img src="esquemas/saida/02_potenciometro.png" alt="A mesma montagem com o potenciômetro, os dois fios curtos e o fio amarelo até o pino D34">
<figcaption>Figura 2. Passos 3 a 6: o potenciômetro, os dois fios curtos e o fio amarelo, do pino do meio até o D34.</figcaption>
</figure>

> **Fala:** Agora o circuito, com a placa fora do USB. Dois fios levam o três vê três e o GND da placa até as linhas vermelha e azul da protoboard. O potenciômetro tem três pinos: os das pontas vão nessas duas linhas, e o do meio, com o fio amarelo, vai no pino D34. Girando o botão, a tensão no pino do meio vai de zero a três vírgula três volts. Atenção: nunca use o pino VIN, que tem cinco volts.

### Cena 10 · O programa (5:50 a 6:35)

**Onde:** o software Arduino. O programa já vem pronto.

1. No menu **Arquivo → Abrir**, escolha o arquivo `no-potenciometro.ino`, na pasta `telemetria-cria/tutoriais/roteiro-video-novo-no/no-potenciometro`. Ele abre numa janela nova: feche a janela vazia.
2. Clique no botão **⋯**, à direita das guias, escolha **Nova Guia** e dê o nome `credenciais.h`. Cole as seis linhas abaixo:

   ```
   #define WIFI_SSID    "nome-do-wifi"
   #define WIFI_SENHA   "senha-do-wifi"
   #define MQTT_HOST    "192.168.0.10"
   #define MQTT_PORTA   1883
   #define MQTT_USUARIO "teste"
   #define MQTT_SENHA   "senha-do-projeto"
   ```

3. Troque quatro valores, sempre entre as aspas:

   | Linha | O que escrever |
   | --- | --- |
   | `WIFI_SSID` | O nome do Wi-Fi da telemetria |
   | `WIFI_SENHA` | A senha desse Wi-Fi |
   | `MQTT_HOST` | O endereço do servidor, anotado na cena 5 |
   | `MQTT_PORTA` | Não mexa |
   | `MQTT_USUARIO` | Não mexa: é o nome do projeto, `teste` |
   | `MQTT_SENHA` | A senha do projeto `teste`, digitada no instalador |

4. Volte para a primeira guia e mostre esta linha. O `14` é o número do nó. Serve qualquer número que ainda não esteja no painel:

   ```
   CriaNo no("teste", "no14");
   ```

5. Mostre, sem mexer, a linha que envia a medida. Ela diz o nome da medida, o valor e a unidade:

   ```
   no.publicar("tensao", lerTensao(), "V");
   ```

> **Fala:** O programa já vem pronto. Abrimos o arquivo no software Arduino e fazemos duas coisas. Primeira: criamos uma guia nova, chamada credenciais ponto h, colamos seis linhas e trocamos quatro valores: o nome e a senha do Wi-Fi, o endereço do servidor que anotamos e a senha do projeto teste. Segunda: conferimos o número do nó, catorze. Dois nós não podem ter o mesmo número. Esta outra linha é a que envia a medida: o nome, o valor e a unidade, volts.

### Cena 11 · Enviar o programa para a placa (6:35 a 7:15)

**Onde:** o software Arduino, com a placa ligada no USB.

1. Ligue a placa no computador com o cabo USB.
2. No menu **Ferramentas → Placa → esp32**, escolha **DOIT ESP32 DEVKIT V1**.
3. No menu **Ferramentas → Porta**, escolha a porta USB que apareceu, em geral `/dev/ttyUSB0`.
4. Clique no botão da seta para a direita (**→**), o segundo no alto da janela, ou aperte `Ctrl` + `U`. O primeiro envio demora alguns minutos: pause a gravação. Se o envio ficar parado em `Connecting...`, segure o botão **BOOT** da placa.
5. Abra **Ferramentas → Monitor Serial**, escolha a velocidade **115200 baud** e aperte o botão **EN** da placa, para ela começar de novo.

**Aparece:** a placa conta o que está fazendo. Entre outras, saem estas linhas:

```
[cria] nó cria/teste/no14, biblioteca CriaTelemetria 0.2.0
[cria] Wi-Fi conectado, IP 192.168.0.23
[cria] conectado ao broker; status online em cria/teste/no14/status
[cria] relógio acertado: 2026-12-08 13:05:42 UTC
[cria] cria/teste/no14/tensao {"valor":1.652,"unidade":"V", ...}
```

A hora pode levar até meio minuto para chegar; antes dela, nada é medido. Depois, a última linha se repete a cada 2 segundos. O número depois de `"valor"` é a tensão. A placa escreve com ponto no lugar da vírgula: `1.652` é 1,652 V.

> **Fala:** Ligamos a placa no computador com o cabo USB. No menu Ferramentas, escolhemos a placa e a porta, e clicamos na seta para enviar. A primeira vez demora alguns minutos. Depois abrimos o Monitor Serial e apertamos o botão EN da placa. Ela conta o que fez: entrou no Wi-Fi, achou o servidor, acertou o relógio e começou a enviar a medida.

### Cena 12 · Ver no painel (7:15 a 7:40)

**Onde:** visão "Painel com bancada": o painel no navegador, com o cartão `teste/no14`, e a câmera no canto, mostrando a mão girando o potenciômetro.

Confira na bancada antes de gravar: perto das pontas, o painel pode mostrar um pouco mais que 0 V e um pouco menos que 3,3 V, porque o ESP32 não mede bem os extremos.

> **Fala:** Olhe o painel: o cartão do nó catorze apareceu sozinho. Ninguém precisou avisar o servidor. Giramos o botão, e o gráfico acompanha.

## Fecho

### Cena 13 · O resultado (7:40 a 8:00)

**Onde:** o painel com o nó novo; por cima, na edição, as logos e o texto "Projeto financiado pela FACEPE · Edital nº 19/2026-FACEPE (Espaços CRIA) · Processo ARC-0645-1.03/26".

> **Fala:** Do computador vazio ao primeiro sensor no painel. Para o servidor ficar sempre ligado, veja o roteiro escrito. Projeto financiado pela FACEPE, edital Espaços CRIA.

## Depois do vídeo

### Deixar o servidor sempre ligado

O painel desliga quando a janela do `npm start` é fechada. Para ele ligar sozinho sempre que o computador for ligado, instale o serviço que vem no projeto.

**Passo 1.** Pare o painel: no terminal do `npm start`, aperte `Ctrl` + `C`.

**Passo 2.** Copie o arquivo do serviço e veja onde está o Node.js:

```
mkdir -p ~/.config/systemd/user
cd ~/telemetria-cria/servidor/ferramentas/systemd
cp telemetria-servidor.service ~/.config/systemd/user/
which node
```

**Passo 3.** Abra a cópia no editor de texto:

```
xed ~/.config/systemd/user/telemetria-servidor.service
```

**Passo 4.** Acerte só estas duas linhas. Troque `SEU_USUARIO` pelo nome do seu usuário e o caminho do Node.js pelo que o `which node` mostrou. O ` src/servidor.js` do fim fica como está:

```
WorkingDirectory=/home/SEU_USUARIO/telemetria-cria/servidor
ExecStart=/home/SEU_USUARIO/.nvm/versions/node/v22.X.Y/bin/node src/servidor.js
```

**Passo 5.** Salve, feche o editor e ligue o serviço:

```
systemctl --user daemon-reload
systemctl --user enable --now telemetria-servidor.service
loginctl enable-linger $USER
```

O último comando mantém o serviço ligado mesmo sem ninguém com a conta aberta. Para conferir, `systemctl --user status telemetria-servidor` deve mostrar `active (running)`.

### Reservar o endereço do servidor no roteador

O roteador pode dar outro endereço ao servidor depois de um reinício, e os nós deixariam de achá-lo. Na página do roteador, reserve o endereço atual para o servidor. O guia completo mostra as telas na seção 13.5.

### Conferir a saúde do servidor

```
curl http://localhost:3000/saude
```

A resposta começa com `{"ok":true`. É a mesma informação das três linhas do `npm start`, útil quando o servidor roda como serviço e não há janela para olhar.

## Pelo terminal, com o Arduino CLI

O Arduino CLI faz pelo terminal o que o software Arduino faz pelos menus. **O vídeo não precisa dele.** Ele é útil para preparar vários computadores de uma vez. As placas e as bibliotecas instaladas por um aparecem no outro; só o endereço extra das placas é configurado em cada um.

**Instalar.** O instalador põe o programa na pasta `bin` de onde o terminal estiver; por isso o `cd ~` vem primeiro:

```
cd ~
ENDERECO=https://raw.githubusercontent.com/arduino/arduino-cli
curl -fsSL $ENDERECO/master/install.sh | sh
```

O programa fica em `~/bin`. Saia da sua conta e entre de novo para o terminal achar o comando.

**Preparar o ESP32 e a biblioteca**, no lugar do passo C da cena 8. Se o primeiro comando reclamar que o arquivo já existe, siga em frente:

```
arduino-cli config init
arduino-cli config add board_manager.additional_urls \
  https://espressif.github.io/arduino-esp32/package_esp32_index.json
arduino-cli core update-index
arduino-cli core install esp32:esp32@3.3.12
arduino-cli lib install PubSubClient
```

A barra invertida no fim da segunda linha só continua o comando na linha de baixo.

**Enviar o programa**, no lugar da cena 11. A biblioteca da rede precisa estar copiada (passo B da cena 8) e o arquivo `credenciais.h` precisa existir na pasta `no-potenciometro`:

```
cd ~/telemetria-cria/tutoriais/roteiro-video-novo-no
arduino-cli board list
arduino-cli compile --fqbn esp32:esp32:esp32doit-devkit-v1 no-potenciometro
arduino-cli upload -p /dev/ttyUSB0 \
  --fqbn esp32:esp32:esp32doit-devkit-v1 no-potenciometro
arduino-cli monitor -p /dev/ttyUSB0 -c baudrate=115200
```

## Se algo der errado

### No servidor

| O que acontece | O que conferir |
| --- | --- |
| O autoteste do instalador mostra `FALHA` | Rode o instalador de novo: ele mantém o que já foi feito e refaz o teste. Se continuar, veja o motivo com `sudo journalctl -u mosquitto -n 50` |
| `Comando 'nvm' não encontrado` | Faltou o `source ~/.bashrc`. Feche o terminal e abra outro |
| O `npm start` diz `Falta MQTT_SENHA no .env` | O instalador não terminou: rode-o de novo. Se a mensagem continuar, veja o que fazer em `servidor/base/README.md` |
| O `npm start` termina com `EADDRINUSE` | Já existe um painel ligado, em outra janela ou como serviço |
| O painel abre no servidor, mas não no celular | O celular está em outro Wi-Fi, ou o firewall está ativo e a porta 3000 não foi liberada |

### No software Arduino

| O que acontece | O que conferir |
| --- | --- |
| O software Arduino não abre | Acrescente a opção `--no-sandbox` no fim do comando que o abre |
| Os menus estão em inglês | Em **File → Preferences**, troque **Language** para português e reinicie o programa |
| Nenhuma porta aparece no menu **Ferramentas** | O cabo USB é só de carga: troque por um de dados. O comando `ls /dev/ttyUSB*` mostra se o computador enxerga a placa |
| O envio para com `Permission denied` | Faltou reiniciar o computador depois do comando do `dialout` (cena 2), ou o Monitor Serial de outra janela está usando a porta |
| Erro `Falta o credenciais.h` | A guia nova não se chama exatamente `credenciais.h` |
| Erro `CriaTelemetria.h: No such file or directory` | A biblioteca da rede não foi copiada (passo B da cena 8) |

### No Monitor Serial e no painel

Os avisos da placa saem no máximo um a cada meio minuto: espere um pouco antes de concluir.

| O que acontece | O que conferir |
| --- | --- |
| `rede não encontrada` | O nome do Wi-Fi está escrito diferente, ou a rede é só de 5 GHz |
| `o ponto de acesso recusou a conexão` | A senha do Wi-Fi está errada |
| `usuário ou senha recusados` | A senha do projeto `teste` está errada |
| `servidor não respondeu` | O endereço do servidor está errado, ou o servidor está desligado |
| `esperando a hora do servidor` | O relógio do servidor não respondeu: confira com `systemctl is-active chrony` |
| O número no painel fica parado perto de 0 V ou perto de 3,3 V | O fio amarelo está num pino da ponta do potenciômetro. Ele vai no pino do meio |
| O número muda sozinho, sem girar o botão | O fio amarelo está solto |
| O cartão do nó fica alternando entre on-line e off-line | Outro nó usa o mesmo número. Escolha outro número |

O guia completo (`tutoriais/02-guia-completo.md`) explica cada peça com mais detalhe.

## Arquivos desta pasta

| Arquivo | O que é |
| --- | --- |
| `comandos.txt` | Todos os comandos do vídeo, na ordem, para copiar e colar |
| `no-potenciometro/no-potenciometro.ino` | O programa do nó, pronto para abrir no software Arduino |
| `esquemas/saida/01_alimentacao.png` e `02_potenciometro.png` | As duas figuras da montagem |
| `esquemas/saida/*.fzz` | As mesmas montagens, para abrir no Fritzing. Precisam das peças do repositório `claudin-rob` |
| `esquemas/esquemas.py` | O programa que desenha as montagens |
