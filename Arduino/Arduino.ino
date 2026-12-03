/*
  SCT013_ACCurrent
  Reads the current from a YHDC SCT013-020 (20A/1V) sensor through the
  analog output (AN) of the AC Current click on A0 and sends each
  measurement over the serial port as a JSON line, at 100 Hz:

    {"millis":123450,"current":1.234}

  Timing: each loop measures how long reading/sending took with micros() and
  waits for the rest of the 10 ms period, so the rate is ~100 Hz (small errors
  accumulate over time, which is fine here). "millis" is the time of the
  sample, taken right before analogRead().

  Serial load: ~35 bytes per line x 100 Hz = 3.5 kB/s, ~30% of 115200 baud.
  Each line fits the 64-byte serial TX buffer, so printing does not block.

  AC Current click (schematic v100) front end, powered at 3.3V:
    1:2 divider (R1/R2) -> x8.5 amplifier (OP1B, half-wave rectifies on a
    single supply) -> RC average (R5/C3, tau = 1 s) -> buffer (OP1A) -> AN.
    Theoretical AN = 0.0945 V per A RMS.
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

const int sensorPin = A0;              // Analog pin connected to the AN pin of the AC Current click
const float voltageRef = 3.3;          // Reference voltage (3.3V on AREF; measure it and put the real value)
const int resolution = 1024;           // ADC resolution
const float sensitivity = 0.04651;    // AN volts per amp (calibrated value)
const unsigned long periodUs = 10000;  // [microsecons]; sampling period: 10 ms = 100 Hz

void setup()
{
  analogReference(EXTERNAL); // Use the 3.3V on AREF: must run before any analogRead()
  analogRead(sensorPin);     // Discard the first reading after changing the reference
  Serial.begin(115200); // Initialize serial communication (same baudrate as MADS arduino.plugin)
}

void loop()
{
  unsigned long start = micros();                                 // Start of this loop

  unsigned long t = millis();                                     // Time of this sample [ms]
  int sensorValue = analogRead(sensorPin);                        // Read the raw value
  float voltage = (sensorValue / (float)resolution) * voltageRef; // Convert to voltage
  float current = voltage / sensitivity;                          // Current in Amperes (no offset: 0 V = 0 A)

  // Create the JSON object: only time and current
  StaticJsonDocument<64> jsonDoc;
  jsonDoc["millis"] = t;          // not "timestamp": that key is reserved for the MADS timestamp
  jsonDoc["current"] = serialized(String(current, 3)); // 3 decimals = 1 mA, keeps the line short
  jsonDoc["voltage"] = serialized(String(voltage, 6));

  // Serialize straight to the serial port, one line per sample
  serializeJson(jsonDoc, Serial);
  Serial.println();

  // Wait for the rest of the period: loop period = 10 ms 
  unsigned long elapsed = micros() - start;
  if (elapsed < periodUs)
    delayMicroseconds(periodUs - elapsed);
}
