---
title: "Tutorial: fixar o IP de um computador da rede"
subtitle: "Rede de Telemetria do Espaço CRIA: como fazer o servidor ter sempre o mesmo endereço, pelo roteador ou no próprio computador"
author: "ETE Epitácio Pessoa · projeto FACEPE ARC-0645"
date: "Versão de 08/12/2026"
---

<p align="center" class="logos">
  <img src="imagens/logos/cria.png" alt="Espaço CRIA" height="46" style="height: 46px">
  &nbsp;&nbsp;
  <img src="imagens/logos/ete.png" alt="ETE Epitácio Pessoa" height="46" style="height: 46px">
  &nbsp;&nbsp;
  <img src="imagens/logos/nct.png" alt="NCT: Núcleo de Estudos em Ciências e Tecnologia" height="46" style="height: 46px">
  &nbsp;&nbsp;
  <img src="imagens/logos/facepe.png" alt="FACEPE: Fundação de Amparo à Ciência e Tecnologia do Estado de Pernambuco" height="46" style="height: 46px">
  &nbsp;&nbsp;
  <img src="../logos/logo-see-pe-fundo-branco.png" alt="Governo de Pernambuco: Secretaria de Educação" height="36" style="height: 36px">
</p>

## Para que serve

Todo aparelho ligado a uma rede tem um **endereço IP**, um número parecido com `192.168.0.4`. É por esse número que os outros aparelhos o encontram. Na telemetria, os nós (as plaquinhas com sensor) e os navegadores acham o servidor (o computador que recebe as medidas) pelo IP dele. No passo a passo da instalação, o IP do servidor é chamado de "endereço do servidor".

Quem distribui esses números é o roteador, e ele pode dar **outro número** ao mesmo computador depois de um reinício ou de uma queda de energia. Quando isso acontece com o servidor, os nós continuam procurando o endereço antigo e param de enviar medidas.

Fixar o IP é garantir que o computador tenha sempre o mesmo número. Este tutorial mostra dois caminhos.

| Caminho | Onde se mexe | Quando usar |
| --- | --- | --- |
| **A. Reserva no roteador** | Na página do roteador | Sempre que você tiver a senha do roteador. É o mais seguro: nada muda no computador |
| **B. IP fixo no computador** | No próprio computador | Quando não há acesso ao roteador |

Escolha um só. Quem fizer os dois precisa usar o mesmo número nos dois; nesse caso o número pode ser um dos que o roteador distribui, porque a reserva impede que ele seja entregue a outro aparelho.

## Palavras novas

| Palavra | O que quer dizer |
| --- | --- |
| **Endereço IP** | O número do aparelho na rede, com quatro partes separadas por ponto: `192.168.0.4` |
| **Roteador** | O aparelho que cria a rede e distribui os endereços |
| **DHCP** | O serviço do roteador que entrega um endereço a cada aparelho que se conecta |
| **Gateway** | O endereço do próprio roteador, a "porta de saída" da rede. Em geral termina em `.1` |
| **Máscara** | Diz quais endereços são da mesma rede. Em redes pequenas é `255.255.255.0`, que também se escreve `/24` |
| **DNS** | O serviço que troca nomes de sites por endereços. Sem ele, a internet parece não funcionar |
| **Endereço MAC** | O número de fábrica da placa de rede, com seis pares de letras e números. É por ele que o roteador reconhece o computador |

## 1. Anote os dados da rede

Vale para os dois caminhos. No computador que terá o IP fixo, abra o terminal (`Ctrl` + `Alt` + `T`) e rode:

```
nmcli device show
```

A resposta traz um bloco de linhas para cada placa de rede. Se ela não couber na tela, role com as setas e aperte `q` para sair. Interessa o bloco que tem a linha `IP4.ADDRESS` e é do tipo `wifi` ou `ethernet` (cabo). Dele, importam estas linhas:

```
GENERAL.TYPE:        wifi
GENERAL.CONNECTION:  NOME-DO-WIFI Automático(a)
IP4.ADDRESS[1]:      192.168.0.4/24
IP4.GATEWAY:         192.168.0.1
IP4.DNS[1]:          192.168.0.1
```

Anote num papel:

| O que | Onde está | No exemplo |
| --- | --- | --- |
| Nome da conexão | `GENERAL.CONNECTION` | `NOME-DO-WIFI Automático(a)` |
| Endereço atual e máscara | `IP4.ADDRESS` | `192.168.0.4`, máscara `/24` |
| Gateway (o roteador) | `IP4.GATEWAY` | `192.168.0.1` |
| DNS | `IP4.DNS` | `192.168.0.1` |

O nome da conexão não é só o nome do Wi-Fi: no Linux Mint ele costuma vir seguido de `Automático(a)`. Os comandos deste tutorial que pedem `NOME_DA_CONEXAO` usam esse nome inteiro, entre aspas.

No Windows, o comando é `ipconfig /all`, digitado no **Prompt de Comando**. Ele mostra o *Endereço IPv4*, a *Máscara de Sub-rede*, o *Gateway Padrão* e os *Servidores DNS*.

## 2. Caminho A: reservar o endereço no roteador

O roteador continua distribuindo os endereços, mas passa a guardar um deles para o seu computador. Os nomes dos menus mudam de um roteador para outro; a ideia é sempre a mesma.

1. **Entre no roteador.** Num navegador, digite o endereço do gateway anotado na seção 1, por exemplo `http://192.168.0.1`, e entre com a senha de administração. Ela costuma estar numa etiqueta embaixo do aparelho, ou foi criada por quem instalou o roteador.
2. **Ache a parte do DHCP.** Procure por "Servidor DHCP", "Rede local" ou "LAN". Às vezes fica dentro de "Avançado".
3. **Ache o seu computador na lista de aparelhos conectados.** A lista mostra o nome, o endereço MAC e o IP de cada um. Reconheça a linha do seu computador pelo IP anotado na seção 1 e copie o endereço MAC dela.
4. **Crie a reserva.** Procure "Reserva de endereço" ou "DHCP estático", clique em adicionar, preencha o MAC copiado e o IP que o computador já tem, e salve.
5. **Confira.** A reserva está certa quando a linha dela traz o mesmo MAC e o mesmo IP da linha do computador na lista de aparelhos, e está habilitada. Reinicie o computador e rode `hostname -I` no terminal: o endereço deve ser o mesmo de antes.

As duas telas abaixo são do roteador da telemetria, um TP-Link AX3000. A primeira mostra a página do Servidor DHCP; a segunda, a lista de aparelhos e a reserva criada.

![A página Servidor DHCP do TP-Link AX3000](imagens/roteador-dhcp.png)

![A Lista de Clientes e a reserva criada para o servidor](imagens/roteador-reserva.png)

Dois cuidados:

- **A reserva vale para uma placa de rede.** Se o computador trocar o Wi-Fi pelo cabo, a placa é outra, com outro MAC, e a reserva precisa ser refeita.
- **O computador não pode usar MAC aleatório no Wi-Fi.** Alguns aparelhos inventam um MAC diferente a cada conexão, e aí o roteador não os reconhece. No Linux Mint e no Ubuntu isso vem desligado. Para conferir, rode o comando abaixo com o nome da conexão anotado na seção 1. Em branco, que é o normal, está certo; só a resposta `random` é problema.

```
nmcli -g 802-11-wireless.cloned-mac-address connection show "NOME_DA_CONEXAO"
```

Fez a reserva? Pule a seção 3 e vá para a seção 4.

## 3. Caminho B: IP fixo no próprio computador

Aqui é o computador que passa a dizer "meu endereço é este", sem perguntar ao roteador.

### 3.1 Escolha o endereço

O risco deste caminho é o roteador entregar o mesmo número a outro aparelho. Para evitar:

- **Mantenha as três primeiras partes** do endereço atual. Se o computador está em `192.168.0.4`, o novo endereço começa com `192.168.0.`.
- **Escolha um final alto**, entre 250 e 254. O roteador da telemetria distribui do 2 ao 249, e muitos outros também deixam esses números de fora, mas não todos. Se você conseguir ver a página do roteador, confira a faixa que ele distribui (o "Pool de Endereços IP" da primeira figura) e escolha um número fora dela. Não use o final do gateway, nem 0, nem 255.
- **Veja se o número está em uso.** O comando abaixo chama o endereço três vezes:

```
ping -c 3 192.168.0.250
```

Perto do fim da resposta há uma linha que termina em `packet loss` (perda de pacotes). Se ela disser `100% packet loss`, ninguém respondeu: nenhum aparelho ligado agora usa esse número. Se disser `0% packet loss`, alguém já o usa: escolha outro. O teste só enxerga os aparelhos ligados naquele momento.

Estas regras valem para a máscara `/24`, a comum em redes pequenas. Se a máscara anotada for outra, peça ajuda a quem cuida da rede.

Neste tutorial, o endereço escolhido é `192.168.0.250`, com gateway e DNS em `192.168.0.1`.

### 3.2 No Linux Mint ou no Ubuntu, pela janela

1. Abra o menu e procure **Configuração avançada de rede**. Se preferir, digite no terminal `nm-connection-editor`.
2. Na janela **Conexões de rede**, dê dois cliques na conexão em uso: a que tem o nome anotado na seção 1.
3. Abra a aba **Configurações IPv4**.
4. Em **Método**, troque **Automático (DHCP)** por **Manual**.
5. Clique em **Adicionar** e preencha a linha:

   | Campo | O que escrever | No exemplo |
   | --- | --- | --- |
   | Endereço | O endereço escolhido | `192.168.0.250` |
   | Máscara de rede | A máscara anotada | `24` |
   | Gateway | O endereço do roteador | `192.168.0.1` |

6. No campo dos **servidores DNS**, escreva o DNS anotado. Se quiser um segundo DNS, de garantia, acrescente outro depois de uma vírgula: `192.168.0.1, 8.8.8.8` (o `8.8.8.8` é um DNS público do Google; é opcional).
7. Clique em **Salvar**.
8. Desligue e ligue a chave do Wi-Fi (ou da rede cabeada), no ícone de rede, para o endereço novo valer. A rede cai por alguns segundos e volta sozinha.

### 3.3 No Linux Mint ou no Ubuntu, pelo terminal

É opcional, para quem prefere comandos: faz o mesmo que a seção 3.2. São três comandos. O primeiro mostra o nome da conexão, na coluna `NAME`, na linha em que a coluna `DEVICE` não está vazia. É o mesmo nome anotado na seção 1:

```
nmcli connection show
```

O segundo grava o endereço fixo. Troque `NOME_DA_CONEXAO` pelo nome que apareceu e os números pelos seus. A barra invertida no fim das três primeiras linhas só continua o comando na linha de baixo: copie as quatro linhas juntas. Mantenha o `/24` depois do endereço.

```
nmcli connection modify "NOME_DA_CONEXAO" \
  ipv4.method manual \
  ipv4.addresses 192.168.0.250/24 ipv4.gateway 192.168.0.1 \
  ipv4.dns "192.168.0.1 8.8.8.8"
```

O terceiro religa a conexão, para o endereço novo valer. A rede cai por alguns segundos e volta sozinha. Faça isso sentado na frente do computador, não por acesso remoto: se houver erro de digitação, só dá para corrigir no próprio computador.

```
nmcli connection up "NOME_DA_CONEXAO"
```

### 3.4 No Windows 10 ou 11 (não testado)

> **Atenção:** estes passos não foram testados nos computadores do projeto, que usam Linux. Os nomes podem variar um pouco de uma versão para outra.

1. Abra **Configurações → Rede e Internet**.
2. Clique em **Wi-Fi** e depois nas propriedades da rede em uso, ou em **Ethernet**, se o computador estiver no cabo.
3. Em **Atribuição de IP**, clique em **Editar**.
4. Troque **Automático (DHCP)** por **Manual** e ligue a chave **IPv4**.
5. Preencha o **Endereço IP** (`192.168.0.250`), a **Máscara de sub-rede** (`255.255.255.0`; no Windows 10 o campo é o comprimento do prefixo: `24`), o **Gateway** (`192.168.0.1`) e o **DNS preferencial** (`192.168.0.1`).
6. Clique em **Salvar**.

## 4. Conferir

Vale para os dois caminhos; no caminho A, use o endereço reservado no lugar de `192.168.0.250`. Os comandos são do Linux: no Windows, use `ipconfig` no lugar de `hostname -I` e `ping` sem o `-c 3`. Faça os três testes, nesta ordem.

**O computador ficou com o endereço certo?**

```
hostname -I
```

Se aparecerem vários endereços, procure o que começa igual ao do roteador (`192.168.0.`). Os longos, com dois-pontos, não interessam aqui.

**Ele ainda alcança o roteador?** Perto do fim da resposta, a linha do `packet loss` deve dizer `0% packet loss`.

```
ping -c 3 192.168.0.1
```

**Outro aparelho o encontra?** De outro computador da rede, chame o endereço novo. De novo, `0% packet loss`.

```
ping -c 3 192.168.0.250
```

Por último, **reinicie o computador** e repita o primeiro teste: o endereço tem de continuar o mesmo.

## 5. Na telemetria: o que muda quando o IP muda

Se o servidor ficou com um endereço diferente do que tinha, estes lugares precisam do número novo:

- **Nos nós:** a linha `MQTT_HOST` do arquivo `credenciais.h` de cada placa. Depois de trocar, envie o programa de novo para a placa.
- **No navegador:** o painel passa a abrir em `http://ENDERECO_NOVO:3000`.
- **No gateway USB e no simulador, se rodarem em outro computador:** a linha `SERVIDOR_URL` (ou `MQTT_HOST`) do arquivo `.env` desse computador.

Por isso vale fixar o IP **antes** de enviar o programa para as placas. O programa do painel não precisa de nenhum ajuste: ele atende em qualquer endereço do computador.

## 6. Voltar ao automático

No roteador, basta apagar a reserva. No Linux, pela janela, mude o **Método** de volta para **Automático (DHCP)**, apague a linha do endereço, esvazie o campo dos servidores DNS, salve e desligue e ligue a rede. Pelo terminal, são dois comandos; o primeiro ocupa duas linhas, copiadas juntas:

```
nmcli connection modify "NOME_DA_CONEXAO" \
  ipv4.method auto ipv4.addresses "" ipv4.gateway "" ipv4.dns ""
```

```
nmcli connection up "NOME_DA_CONEXAO"
```

No Windows, mude a **Atribuição de IP** de volta para **Automático (DHCP)**.

## 7. Se algo der errado

| O que acontece | O que conferir |
| --- | --- |
| O computador ficou sem rede depois do IP fixo | O endereço não começa igual ao do roteador, a máscara está errada ou a rede não foi religada. Volte ao automático (seção 6) e confira os dados da seção 1 |
| A rede local funciona, mas os sites não abrem | Faltou o DNS ou o gateway, ou um deles está errado |
| A rede cai de vez em quando, ou aparece aviso de "conflito de IP" | Outro aparelho recebeu o mesmo número. Escolha outro endereço (seção 3.1) ou use a reserva no roteador |
| O endereço volta a mudar depois de um reinício | A mudança foi feita em outra conexão. O Wi-Fi e o cabo têm configurações separadas: fixe na que está em uso |
| A reserva no roteador não funciona no Wi-Fi | O computador usa MAC aleatório (cuidados da seção 2) |
| O comando responde `conexão desconhecida` ou `perfil de conexão inexistente` | O nome está diferente. Copie o nome exato da coluna `NAME`, inteiro e entre aspas. No Linux Mint ele costuma terminar em `Automático(a)` |
| O terminal fica parado mostrando `>` | Só parte do comando foi colada. Aperte `Ctrl` + `C` e cole as linhas juntas |
| Os nós pararam de aparecer no painel depois da mudança | O endereço do servidor mudou e as placas ainda têm o antigo (seção 5) |

Este tutorial só fixa o endereço IPv4, que é o que os nós usam. O guia completo (`02-guia-completo.md`, seções 13.4 e 13.5) traz o mesmo assunto do ponto de vista da instalação do servidor.
