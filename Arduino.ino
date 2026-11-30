/*
  SCT013_ACCurrent
  Reads the current from a YHDC SCT013-020 (20A/1V) sensor through the
  analog output (AN) of the AC Current click on A0 and sends
  each measurement over the serial port as a JSON line.

  AC Current click (schematic v100) front end, powered at 3.3V:
    1:2 divider (R1/R2) -> x8.5 amplifier (OP1B, half-wave rectifies on a
    single supply) -> RC average (R5/C3, tau = 1 s) -> buffer (OP1A) -> AN.
    AN = mean of the half-wave signal = 0.0945 V per A RMS (theoretical).
    The op-amp clips above ~11 A RMS at 3.3V: readings above that are too low.

  ADC reference: external 3.3V on AREF (wire Arduino 3.3V -> AREF).
  Upload this sketch BEFORE connecting the AREF wire.

  Output is read on the Raspberry Pi by the MADS arduino.plugin (115200 baud).
  The time field is called "millis", not "timestamp": MADS adds its own
  "timestamp" only if the message does not already have one.

  Required library: ArduinoJson (Benoit Blanchon), v6 or v7.
  Serial monitor: 115200 baud.
*/

#include <ArduinoJson.h>

const int sensorPin = A0;        // Analog pin connected to the AN pin of the AC Current click
const float voltageRef = 3.3;    // Reference voltage (3.3V on AREF; measure it and put the real value)
const int resolution = 1024;     // ADC resolution
const float sensitivity = 0.0945; // AN volts per amp: 0.05 V/A (SCT013-020) x 0.494 (divider) x 8.5 (gain) x sqrt(2)/pi (rectified mean)
unsigned long timestamp = 0;     // Variable to store the time

void setup()
{
  analogReference(EXTERNAL); // Use the 3.3V on AREF: must run before any analogRead()
  analogRead(sensorPin);     // Discard the first reading after changing the reference

  Serial.begin(115200); // Initialize serial communication (same baudrate as arduino.plugin)
}

void loop()
{
  int sensorValue = analogRead(sensorPin);                        // Read the raw value
  float voltage = (sensorValue / (float)resolution) * voltageRef; // Convert to voltage
  float current = voltage / sensitivity;                          // Compute the current in Amperes (no offset: 0 V = 0 A)
  timestamp = millis();                                           // Time elapsed since startup in milliseconds

  // Create a JSON object
  StaticJsonDocument<200> jsonDoc;
  jsonDoc["millis"] = timestamp; // not "timestamp": that key is reserved for the MADS timestamp
  jsonDoc["sensorValue"] = sensorValue;
  jsonDoc["voltage"] = voltage;
  jsonDoc["current"] = current;

  // Serialize and send to the serial monitor
  String jsonString;
  serializeJson(jsonDoc, jsonString);
  Serial.println(jsonString);

  delay(100); // Pause between measurements
}
