// Nó de exemplo do roteiro em vídeo "Do servidor ao primeiro sensor": um potenciômetro ligado ao ESP32,
// publicado como tensão na Rede de Telemetria do Espaço CRIA.
//
// Montagem (../esquemas/saida/02_potenciometro.png):
//   potenciômetro de 10 kΩ   um extremo -> 3V3   outro extremo -> GND   pino do meio -> GPIO 34 (D34)
// O pino do meio entrega de 0 a 3,3 V conforme o giro. O GPIO 34 é do conversor ADC1, que continua
// funcionando com o Wi-Fi ligado. Nunca ligue o potenciômetro no 5 V (VIN): o pino aguenta até 3,3 V.
//
// Antes de enviar para a placa:
//   1. copie firmware/credenciais.exemplo.h para esta pasta com o nome credenciais.h e preencha
//      (MQTT_USUARIO e o projeto abaixo devem ser o mesmo, "teste");
//   2. troque "no14" por um nó que ainda não apareça no painel.

#include <CriaTelemetria.h>

#if __has_include("credenciais.h")
#include "credenciais.h"
#else
#error "Falta o credenciais.h: copie firmware/credenciais.exemplo.h para a pasta deste sketch com esse nome."
#endif

const int PINO_POT = 34;
// No vídeo, uma leitura a cada 2 s deixa o giro do botão visível no painel. O padrão da rede é 10 s.
const uint32_t INTERVALO_MS = 2000;

CriaNo no("teste", "no14");

// Média de 20 leituras, em volts. analogReadMilliVolts já aplica a calibração de fábrica do ESP32.
// A divisão por 20 é inteira (descarta menos de 1 mV); a por 1000.0 passa de milivolts para volts.
double lerTensao() {
  uint32_t soma = 0;
  for (int i = 0; i < 20; i++) {
    soma += analogReadMilliVolts(PINO_POT);
    delay(2);
  }
  return soma / 20 / 1000.0;
}

void setup() {
  Serial.begin(115200);
  no.mostrarPublicacoes(true);  // mostra cada leitura no Monitor Serial
  no.iniciar(WIFI_SSID, WIFI_SENHA, MQTT_HOST, MQTT_PORTA, MQTT_USUARIO, MQTT_SENHA);
}

void loop() {
  no.manter();  // cuida do Wi-Fi, do broker, da hora e da fila

  if (no.aCada(INTERVALO_MS)) {
    no.publicar("tensao", lerTensao(), "V");
  }
}
