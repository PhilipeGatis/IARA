"""Circuit definition for the IARA carrier board.

Single source of truth for parts, values, footprints and nets. gen_sch.py turns
it into a KiCad schematic; gen_pcb.py places the same parts on the board.

Pin keys are pin numbers (strings) or pin names; the value is the net name.
A value of None marks the pin as intentionally unconnected.
"""

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C1206 = "Capacitor_SMD:C_1206_3216Metric"
CP10 = "Capacitor_SMD:CP_Elec_10x10"
CP8 = "Capacitor_SMD:CP_Elec_8x10"
SOT23 = "Package_TO_SOT_SMD:SOT-23"
TERM35 = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_PT-1,5-2-3.5-H_1x02_P3.50mm_Horizontal"
TERM35_3 = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_PT-1,5-3-3.5-H_1x03_P3.50mm_Horizontal"
TERM508 = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"
TERM508_3 = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal"
SSR_FP = "carrier:Relay_SolidState_Omron_G3MB-202P_THT"
FUSE372 = "Fuse:Fuse_Littelfuse_372_D8.50mm"
# board outline (mm): the original 100 x 100 carrier plus a 100 mm strip on the right
# for the ESP32-S3 module, USB-C and the mains supply
BOARD_W, BOARD_H = 184.0, 100.0
# primary (mains) region: AC terminal, fuse, varistor and the module's AC pins live
# here and nowhere else; the secondary side keeps a clear band around it
PRIMARY = (143.0, 52.0, 184.0, 100.0)
HALO = 6.0
SLOT = (139.5, 66.0, 140.5, 97.0)   # milled slot between the secondary strip and the primary region
SWITCH = "Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A"
HDR = "Connector_PinHeader_2.54mm:PinHeader_1x%02d_P2.54mm_Vertical"

PARTS = []


def part(prefix, lib_id, value, footprint, pins, block, lcsc="", note="", bom=True):
    PARTS.append(dict(prefix=prefix, lib_id=lib_id, value=value, footprint=footprint,
                      pins=pins, block=block, lcsc=lcsc, note=note, bom=bom))


def R(value, a, b, block, note=""):
    part("R", "Device:R", value, R0603, {"1": a, "2": b}, block, note=note)


def C(value, a, b, block, fp=C0603, note=""):
    part("C", "Device:C", value, fp, {"1": a, "2": b}, block, note=note)


def CP(value, pos, neg, block, fp=CP10, note=""):
    part("C", "Device:C_Polarized", value, fp, {"1": pos, "2": neg}, block, note=note)


def clamp(net, block):
    """BAT54S: COM on the signal, one diode to GND, the other to +3V3."""
    part("D", "Diode:BAT54S", "BAT54S", SOT23, {"A": "GND", "K": "+3V3", "COM": net}, block)


# ---------------------------------------------------------------- power input
B = "power"
# --- Mains input. Everything on nets AC_L_IN, AC_L, AC_N is the primary side
# of the Mean Well module: gen_pcb.py places it fixed, routes it by hand and
# keeps it inside its own keepout, so the autorouter and the pours never touch it.
part("J", "Connector:Screw_Terminal_01x03", "AC IN", TERM508_3,
     {"1": "AC_L_IN", "2": "AC_N", "3": "PE"}, B, lcsc="VERIFICAR",
     note="Entrada 127/220 V: 1 = fase, 2 = neutro, 3 = terra (o terra so passa para a tomada do canister)")
part("F", "Device:Fuse", "T3.15A 250V", FUSE372,
     {"1": "AC_L_IN", "2": "AC_L"}, B, lcsc="C178794",
     note="Littelfuse 37213150411 (TR5, acao retardada, corpo plastico selado, 250 V); aguenta o inrush do modulo (60 A a 230 V) e 3,15 A cobre 127 V (1,8 A tipico). Conferir o passo de 5,08 mm no datasheet")
part("RV", "Device:Varistor", "14D471K", "Varistor:RV_Disc_D15.5mm_W5mm_P7.5mm",
     {"1": "AC_L", "2": "AC_N"}, B, note="Surto de rede, depois do fusivel: se queimar, o fusivel abre")
part("PS", "Converter_ACDC:IRM-60-12", "IRM-30-12", "carrier:Converter_ACDC_MeanWell_IRM-30-xx_THT",
     {"1": "AC_L", "2": "AC_N", "3": "+12V", "4": "GND"}, B,
     note="Classe II, 12 V 2,5 A (30 W; pico real ~1,6 A: 1 bomba + 1 solenoide por vez), isolacao 4,2 kVac, protecao de curto/sobrecarga/sobretensao, EMI classe B embutido")
part("D", "Device:D_Zener", "SMBJ15A", "Diode_SMD:D_SMB", {"K": "+12V", "A": "GND"}, B,
     note="Pico indutivo das bombas no 12 V: o modulo ja limita curto e sobretensao")
CP("470uF 25V", "+12V", "GND", B, fp="Capacitor_SMD:CP_Elec_10x10.5")
C("10uF 50V", "+12V", "GND", B, fp=C1206)
C("100nF", "+12V", "GND", B)

# 12 V -> 5 V buck (also fed by USB when the mains is off, see below)
part("U", "Regulator_Switching:AP63205WU", "AP63205WU", "Package_TO_SOT_SMD:TSOT-23-6",
     {"IN": "+12V", "EN": "+12V", "GND": "GND", "SW": "SW5", "BST": "BST5", "FB": "+5V"}, B)
C("100nF", "BST5", "SW5", B, note="Bootstrap")
part("L", "Device:L", "4.7uH", "Inductor_SMD:L_Changjiang_FXL0630", {"1": "SW5", "2": "+5V"}, B)
C("22uF 25V", "+5V", "GND", B, fp=C1206)
C("22uF 25V", "+5V", "GND", B, fp=C1206)
CP("470uF 16V", "+5V", "GND", B, fp="Capacitor_SMD:CP_Elec_6.3x7.7")
part("D", "Diode:SS34", "SS34", "Diode_SMD:D_SMA", {"A": "VBUS", "K": "+5V"}, B,
     note="USB so alimenta a placa com a rede desligada; o 5 V da placa nunca volta para o PC")

# 5 V -> 3.3 V buck for the ESP32-S3 module (the DevKit's AMS1117 is gone)
part("U", "Regulator_Switching:AP63203WU", "AP63203WU", "Package_TO_SOT_SMD:TSOT-23-6",
     {"IN": "+5V", "EN": "+5V", "GND": "GND", "SW": "SW3", "BST": "BST3", "FB": "+3V3"}, B,
     note="3,3 V fixo, 2 A: folga para o pico do WiFi (~0,5 A) mais sensores e RTC")
C("100nF", "BST3", "SW3", B, note="Bootstrap")
part("L", "Device:L", "4.7uH", "Inductor_SMD:L_Changjiang_FXL0630", {"1": "SW3", "2": "+3V3"}, B)
C("10uF 50V", "+5V", "GND", B, fp=C1206, note="Entrada do buck de 3,3 V")
C("22uF 25V", "+3V3", "GND", B, fp=C1206)
C("22uF 25V", "+3V3", "GND", B, fp=C1206)

# test points (bare pads, not in the BOM)
for net in ("+12V", "+5V", "+3V3", "GND"):
    part("TP", "Connector:TestPoint", net, "TestPoint:TestPoint_THTPad_D1.5mm_Drill0.7mm",
         {"1": net}, B, bom=False)

# ------------------------------------------------------- ESP32-S3 module
B = "mcu"
part("U", "RF_Module:ESP32-S3-WROOM-1", "ESP32-S3-WROOM-1-N8", "RF_Module:ESP32-S3-WROOM-1",
     {"GND": "GND", "3V3": "+3V3", "EN": "EN",
      "IO4": "CH1_CTL", "IO5": "CH2_CTL", "IO6": "CH3_CTL", "IO7": "CH4_CTL",
      "IO15": "CH5_CTL", "IO16": "CH6_CTL", "IO17": "CH7_CTL", "IO18": "CH8_CTL",
      "IO8": "CAN_CTL", "IO9": "BTN", "IO10": "TFT_CS", "IO11": "TFT_MOSI_MCU",
      "IO12": "TFT_SCK_MCU", "IO13": "TFT_DC", "IO14": "HB",
      "IO1": "US_RX", "IO2": "US_TX", "IO42": "FLOAT", "IO41": "REED_SENSE",
      "IO40": "I2C_SCL", "IO39": "I2C_SDA", "IO48": "CH9_B_CTL", "IO47": "CH9_A_CTL",
      "IO21": "PUMP_SENSE", "IO0": "BOOT", "USB_D-": "USB_DM", "USB_D+": "USB_DP",
      "IO3": None, "IO46": None, "IO45": None, "IO35": None, "IO36": None, "IO37": None,
      "IO38": None, "RXD0": None, "TXD0": None}, B,
     note="Antena na borda da placa, sem cobre nem GND sob ela. Sem PSRAM: GPIO35-37 ficam livres")
CP("1000uF 10V", "+3V3", "GND", B, fp="Capacitor_SMD:CP_Elec_8x10.5",
   note="Correcao do brownout, agora junto ao pino 3V3 do modulo")
C("100nF", "+3V3", "GND", B)
C("22uF 25V", "+3V3", "GND", B, fp=C1206, note="Perto do pino 3V3 do modulo")
# reset and download mode
R("10k", "+3V3", "EN", B, note="Pull-up do EN")
C("1uF", "EN", "GND", B, note="Atraso de power-on")
part("SW", "Switch:SW_Push", "RESET", SWITCH, {"1": "EN", "2": "GND"}, B)
R("10k", "+3V3", "BOOT", B, note="GPIO0 alto = boot normal")
part("SW", "Switch:SW_Push", "BOOT", SWITCH, {"1": "BOOT", "2": "GND"}, B,
     note="Segurar BOOT e apertar RESET entra no modo de gravacao")

# ----------------------------------------------------------------- USB-C
B = "usb"
part("J", "Connector:USB_C_Receptacle_USB2.0_16P", "USB-C", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
     {"A1": "GND", "B12": "GND", "A12": "GND", "B1": "GND", "SH": "GND",
      "A4": "VBUS", "B9": "VBUS", "A9": "VBUS", "B4": "VBUS",
      "A5": "USB_CC1", "B5": "USB_CC2", "A6": "USB_DP", "B6": "USB_DP",
      "A7": "USB_DM", "B7": "USB_DM", "A8": None, "B8": None}, B,
     note="Gravacao e log pelo USB nativo do S3 (GPIO19/20), sem chip serial")
R("4.7k", "USB_CC1", "GND", B, note="Rd: o PC liga o VBUS (4,7k fica dentro dos 5,1k +-20%)")
R("4.7k", "USB_CC2", "GND", B)
part("U", "Power_Protection:USBLC6-2SC6", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6",
     {"1": "USB_DM", "6": "USB_DM", "3": "USB_DP", "4": "USB_DP", "2": "GND", "5": "VBUS"}, B,
     note="ESD no D+/D-")

# --------------------------------------------------- board temperature
B = "temp"
part("U", "Sensor_Temperature:LM75B", "LM75BD", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
     {"SDA": "I2C_SDA", "SCL": "I2C_SCL", "O.S.": None, "GND": "GND",
      "A2": "GND", "A1": "GND", "A0": "GND", "+Vs": "+3V3"}, B,
     note="I2C 0x48, perto do modulo AC: o firmware corta as bombas se esquentar")
C("100nF", "+3V3", "GND", B)

# ---------------------------------------------------------------- channels
CHANNELS = [
    (1, "FERT1", "0.75A"), (2, "FERT2", "0.75A"), (3, "FERT3", "0.75A"),
    (4, "FERT4", "0.75A"), (5, "PRIME", "0.75A"), (6, "DRAIN", "0.75A"),
    (7, "REFILL", "0.5A"), (8, "SOLENOID", "0.75A"),
]
for n, name, hold in CHANNELS:
    B = "ch%d" % n
    pos = "CH%d_POS" % n
    neg = "CH%d_NEG" % n
    ptc_out = "REED_A" if n == 7 else pos
    R("100R", "CH%d_CTL" % n, "CH%d_G" % n, B)
    R("10k", "CH%d_G" % n, "GND", B, note="Pull-down: canal desligado no boot")
    part("Q", "Transistor_FET:AO3400A", "AO3400A", SOT23,
         {"G": "CH%d_G" % n, "S": "GND", "D": neg}, B)
    part("F", "Device:Polyfuse", "PTC %s hold" % hold, "Fuse:Fuse_1812_4532Metric",
         {"1": "+12V_PUMP", "2": ptc_out}, B)
    part("D", "Diode:SS34", "SS34", "Diode_SMD:D_SMA", {"K": pos, "A": neg}, B,
         note="Flyback na placa (o da ponta do fio continua)")
    R("4.7k", pos, "CH%d_LED" % n, B)
    part("D", "Device:LED", "LED green", "LED_SMD:LED_0805_2012Metric",
         {"A": "CH%d_LED" % n, "K": neg}, B, note="Aceso = canal energizado")
    part("J", "Connector:Screw_Terminal_01x02", "CH%d %s" % (n, name), TERM35,
         {"1": pos, "2": neg}, B, note="1 = +12V, 2 = retorno (MOSFET)")

# reed: the only path from the CH7 PTC to the refill pump's +12 V
B = "ch7"
part("J", "Connector:Screw_Terminal_01x02", "REED", TERM35,
     {"1": "REED_A", "2": "CH7_POS"}, B, note="Reed NA em serie com o +12V do recalque")
R("10k", "CH7_POS", "REED_DIV", B, note="Divisor 12,5 V -> 3,1 V")
R("3.3k", "REED_DIV", "GND", B)
C("100nF", "REED_DIV", "GND", B)
clamp("REED_DIV", B)
R("1k", "REED_DIV", "REED_SENSE", B)

# ---------------------------------------------------------------- heartbeat
# The pumps' +12 V exists only while the firmware keeps toggling GPIO14. The
# coupling capacitor passes edges, never a level: a pin stuck high, stuck low,
# in reset or in the bootloader leaves HB_DC to bleed down through 470k (tau 0.47 s),
# the AO3400A turns off and the 100k pulls the P-MOSFET gate to its source.
B = "hb"
R("100R", "HB", "HB_R", B, note="GPIO14: onda quadrada vinda do loop")
C("1uF", "HB_R", "HB_AC", B, note="So passa borda, nunca nivel parado")
part("D", "Diode:BAT54S", "BAT54S", SOT23, {"A": "GND", "COM": "HB_AC", "K": "HB_DC"}, B,
     note="Bomba de carga: retifica as bordas")
C("1uF", "HB_DC", "GND", B)
R("470k", "HB_DC", "GND", B, note="Sem borda por ~1 s: corta o 12V das bombas")
part("Q", "Transistor_FET:AO3400A", "AO3400A", SOT23, {"G": "HB_DC", "S": "GND", "D": "HB_PULL"}, B)
R("47k", "HB_PULL", "PUMP_G", B)
R("100k", "+12V", "PUMP_G", B, note="Vgs = -8,5 V ligado, 0 V desligado")
part("Q", "Transistor_FET:IRF7404", "AO4407A", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
     {"S": "+12V", "G": "PUMP_G", "D": "+12V_SW"}, B,
     note="Chave geral do 12V dos 8 canais (P-MOSFET 30V 12A)")
C("10uF 50V", "+12V_SW", "GND", B, fp=C1206)
# total pump current: every channel's 12 V passes this shunt. Current with
# all channels off means a shorted MOSFET; the firmware then stops the
# heartbeat and the P-MOSFET above cuts the whole rail.
part("R", "Device:R", "0.05R 1W", "Resistor_SMD:R_2512_6332Metric",
     {"1": "+12V_SW", "2": "+12V_PUMP"}, B, note="Shunt: 320 mV = 6,4 A, resolucao 0,2 mA")
part("U", "Sensor_Energy:INA219AxD", "INA219AIDR", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
     {"A1": "GND", "A0": "+3V3", "SDA": "I2C_SDA", "SCL": "I2C_SCL", "VS": "+3V3", "GND": "GND",
      "IN+": "+12V_SW", "IN-": "+12V_PUMP"}, B,
     note="I2C 0x41: corrente total das bombas + tensao do 12V")
C("100nF", "+3V3", "GND", B)
R("4.7k", "+12V_PUMP", "PUMP_LED", B)
part("D", "Device:LED", "LED green", "LED_SMD:LED_0805_2012Metric", {"A": "PUMP_LED", "K": "GND"}, B,
     note="Aceso = bombas habilitadas")
R("22k", "+12V_PUMP", "PUMP_DIV", B, note="GPIO21: firmware confere se o corte funciona")
R("6.8k", "PUMP_DIV", "GND", B)
C("100nF", "PUMP_DIV", "GND", B)
R("1k", "PUMP_DIV", "PUMP_SENSE", B)

# ------------------------------------------------------------- canister SSR
B = "ssr"
R("100R", "CAN_CTL", "SSR_SIG", B)
R("10k", "SSR_SIG", "GND", B, note="Mantem o nivel do boot igual ao GPIO2 de hoje")
part("Q", "Transistor_FET:AO3400A", "AO3400A", SOT23, {"G": "SSR_SIG", "S": "GND", "D": "SSR_LED_N"}, B,
     note="Liga o LED de entrada do SSR (5 V, ~9 mA): o G3MB exige 4 a 6 V, entao nao da para acionar direto do GPIO de 3,3 V")
part("K", "Relay_SolidState:S102S01", "G3MB-202P DC5", SSR_FP,
     {"1": "+5V", "2": "SSR_LED_N", "3": "AC_SW", "4": "AC_L"}, B, lcsc="VERIFICAR",
     note="Omron G3MB-202P (5 V, zero-cross, snubber interno, 2 A, 75-264 VAC, carga minima 0,1 A). Segue a tensao da entrada. "
          "Isolacao de 2,5 kV entre entrada e saida. Pinos Omron: 3 = +, 4 = -, 2 e 1 = carga")
part("F", "Device:Fuse", "T2A 250V", FUSE372, {"1": "AC_SW", "2": "AC_OUT"}, B, lcsc="VERIFICAR",
     note="Protege o SSR e o cabo do canister (o canister puxa ~0,3 a 1 A). Mesmo corpo do fusivel da entrada")
part("J", "Connector:Screw_Terminal_01x03", "AC OUT", TERM508_3,
     {"1": "PE", "2": "AC_N", "3": "AC_OUT"}, B, lcsc="VERIFICAR",
     note="Saida para a tomada do canister: 1 = terra, 2 = neutro, 3 = fase chaveada")

# ------------------------------------------------------- channel 9: H-bridge
# Reversible output for an electrolysis sterilizer (Chihiros Doctor style:
# titanium MMO mesh, polarity flipped periodically) or a reversible
# peristaltic pump. IN1/IN2 = 10 forward, 01 reverse, 00 coast, 11 brake.
# The INA219 reads the signed load current over I2C (0x40), so the firmware
# can hold a set current in electrolysis mode and catch open/short loads.
B = "ch9"
R("100R", "CH9_A_CTL", "CH9_IN1", B, note="GPIO47")
R("10k", "CH9_IN1", "GND", B, note="Pull-down: ponte parada no boot")
R("100R", "CH9_B_CTL", "CH9_IN2", B, note="GPIO48 (o LED RGB da DevKit v1.1 fica no GPIO38)")
R("10k", "CH9_IN2", "GND", B)
part("F", "Device:Polyfuse", "PTC 0.75A hold", "Fuse:Fuse_1812_4532Metric",
     {"1": "+12V_PUMP", "2": "CH9_VM"}, B, note="Tambem cortado pelo heartbeat")
C("10uF 50V", "CH9_VM", "GND", B, fp=C1206)
C("100nF", "CH9_VM", "GND", B)
part("U", "Driver_Motor:DRV8871DDA", "DRV8871DDAR",
     "Package_SO:HTSOP-8-1EP_3.9x4.9mm_P1.27mm_EP2.4x3.2mm",
     {"1": "GND", "2": "CH9_IN2", "3": "CH9_IN1", "4": "CH9_ILIM", "5": "CH9_VM",
      "6": "CH9_OUT1", "7": "GND", "8": "CH9_OUT2", "9": "GND"}, B,
     note="Ponte H 45V 3,6A, protecao termica e de curto")
R("100k", "CH9_ILIM", "GND", B, note="Limite de corrente ~0,64 A (64/100k)")
part("R", "Device:R", "0.5R 1/2W", "Resistor_SMD:R_1206_3216Metric",
     {"1": "CH9_OUT1", "2": "CH9_A"}, B, note="Shunt: 320 mV = 640 mA, resolucao 20 uA")
part("U", "Sensor_Energy:INA219AxD", "INA219AIDR", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
     {"A1": "GND", "A0": "GND", "SDA": "I2C_SDA", "SCL": "I2C_SCL", "VS": "+3V3", "GND": "GND",
      "IN+": "CH9_OUT1", "IN-": "CH9_A"}, B, note="Corrente com sinal (sentido da polaridade), I2C 0x40")
C("100nF", "+3V3", "GND", B)
part("J", "Connector:Screw_Terminal_01x02", "CH9 PONTE H", TERM35,
     {"1": "CH9_A", "2": "CH9_OUT2"}, B, note="Eletrodos ou peristaltica reversivel")

# ------------------------------------------------------------------ display
B = "tft"
R("33R", "TFT_MOSI_MCU", "TFT_MOSI", B)
R("33R", "TFT_SCK_MCU", "TFT_SCK", B)
part("J", "Connector_Generic:Conn_01x08", "TFT 2.8 ILI9341", HDR % 8,
     {"1": "+5V", "2": "GND", "3": "TFT_CS", "4": "EN", "5": "TFT_DC",
      "6": "TFT_MOSI", "7": "TFT_SCK", "8": "+3V3"}, B,
     note="TFT 2,8\" ILI9341 (240x320, modulo vermelho de 50 x 86 mm). Os 8 primeiros pinos do modulo seguem esta ordem: VCC GND CS RESET DC/RS SDI(MOSI) SCK LED. "
          "VCC em 5 V porque o regulador do modulo precisa de folga (em 3,3 V a saida cai para ~2,2 V), o backlight (LED) fica em 3,3 V. "
          "MISO (pino 9) e os 5 pinos de touch ficam sem uso. Cabo dupont de 8 vias, tambem serve para o ST7735 de 1,8\"")

# ------------------------------------------------------------------- button
B = "btn"
part("J", "Connector_Generic:Conn_01x02", "BOTAO", HDR % 2, {"1": "BTN_IN", "2": "GND"}, B)
R("1k", "BTN_IN", "BTN", B)
R("10k", "+3V3", "BTN", B)
C("100nF", "BTN", "GND", B)

# --------------------------------------------------------------- ultrasonic
B = "us"
part("J", "Connector_Generic:Conn_01x04", "ULTRASSOM A02", HDR % 4,
     {"1": "+3V3", "2": "GND", "3": "US_TXO", "4": "US_RXI"}, B,
     note="1 VCC, 2 GND, 3 TX do sensor, 4 RX (controle) do sensor")
R("1k", "US_TXO", "US_RX", B)
R("10k", "+3V3", "US_RX", B, note="Linha em repouso alto: sensor mudo vira timeout limpo")
clamp("US_RX", B)
R("1k", "US_TX", "US_RXI", B)
CP("100uF 16V", "+3V3", "GND", B, fp="Capacitor_SMD:CP_Elec_6.3x5.4")
C("100nF", "+3V3", "GND", B)

# -------------------------------------------------------------------- float
B = "float"
part("J", "Connector_Generic:Conn_01x02", "BOIA", HDR % 2, {"1": "FLOAT_IN", "2": "GND"}, B)
R("1k", "FLOAT_IN", "FLOAT", B, note="Limita a corrente se 12V chegar ao fio")
R("10k", "+3V3", "FLOAT", B)
clamp("FLOAT", B)
C("100nF", "FLOAT", "GND", B)

# ---------------------------------------------------------------- RTC / I2C
B = "rtc"
# The RTC only has to keep the time across a power cut; NTP corrects it once
# WiFi is up, so the cheapest part with a battery input will do. The PCF8563
# has no VBAT pin, so a BAT54C picks whichever of 3V3 or the coin cell is higher.
part("U", "Timer_RTC:PCF8563T", "PCF8563T", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
     {"OSCI": "RTC_XI", "OSCO": "RTC_XO", "~{INT}": None, "CLKO": None,
      "VSS": "GND", "SDA": "I2C_SDA", "SCL": "I2C_SCL", "VDD": "RTC_VDD"}, B, note="I2C 0x51")
part("Y", "Device:Crystal", "32.768kHz", "Crystal:Crystal_SMD_3215-2Pin_3.2x1.5mm",
     {"1": "RTC_XI", "2": "RTC_XO"}, B)
part("D", "Diode:BAT54C", "BAT54C", SOT23, {"1": "+3V3", "2": "VBAT", "3": "RTC_VDD"}, B,
     note="3V3 ou bateria, o que for maior")
C("100nF", "RTC_VDD", "GND", B)
part("BT", "Device:Battery_Cell", "CR2032", "Battery:BatteryHolder_MYOUNG_BS-07-A1BJ001_CR2032",
     {"+": "VBAT", "-": "GND"}, B)
C("100nF", "VBAT", "GND", B)
R("4.7k", "+3V3", "I2C_SDA", B)
R("4.7k", "+3V3", "I2C_SCL", B)
part("J", "Connector_Generic:Conn_01x04", "I2C EXP", HDR % 4,
     {"1": "+3V3", "2": "GND", "3": "I2C_SDA", "4": "I2C_SCL"}, B)

# --------------------------------------------------------------- mechanical
for _ in range(4):
    part("H", "Mechanical:MountingHole", "M3", "MountingHole:MountingHole_3.2mm_M3", {}, "mech", bom=False)

# nets with no driving pin of their own (ERC power flags)
# +12V and GND are driven by the IRM-30-12 output pins, so they need no flag
POWER_FLAGS = ["+5V", "+3V3", "VBAT", "CH9_VM", "RTC_VDD", "VBUS", "AC_L_IN", "AC_L", "AC_N", "AC_SW", "AC_OUT", "PE"]


# JLCPCB/LCSC part numbers, checked on jlcpcb.com parts search 2026-11-11
# (heartbeat parts checked 2026-11-18)
LCSC = {
    "10k": "C25804", "4.7k": "C23162", "3.3k": "C22978", "1k": "C21190",
    "100R": "C22775", "33R": "C23140", "100nF": "C14663",
    "470k": "C23178", "100k": "C25803", "47k": "C25819", "22k": "C31850", "6.8k": "C23212",
    "1uF": "C15849", "AO4407A": "C16072",
    "DRV8871DDAR": "C75864", "0.05R 1W": "C127698", "INA219AIDR": "C138706", "0.5R 1/2W": "C859934",
    "22uF 25V": "C12891", "10uF 50V": "C13585",
    "470uF 25V": "C3445246", "470uF 16V": "C2977552", "1000uF 10V": "C48935400",
    "100uF 16V": "C2887276",
    "AP63205WU": "C2071056", "4.7uH": "C167220", "AO3400A": "C20917", "SS34": "C8678",
    "BAT54S": "C7420333", "SMBJ15A": "C19077569",
    "PTC 0.75A hold": "C369169", "PTC 0.5A hold": "C369168",
    "PCF8563T": "C7440", "32.768kHz": "C32346", "BAT54C": "C37704", "CR2032": "C2979167", "LED green": "C2297",
    "REED": "C466970",
    "IRM-30-12": "C193294", "ESP32-S3-WROOM-1-N8": "C2913198", "AP63203WU": "C780769",
    "USBLC6-2SC6": "C7519", "USB-C": "C165948", "LM75BD": "C34565", "14D471K": "C2839523",
    "RESET": "C318884", "BOOT": "C318884",
    "TFT 2.8 ILI9341": "C492407", "ULTRASSOM A02": "C2691448",
    "I2C EXP": "C2691448", "BOTAO": "C492401", "BOIA": "C492401",
}


def assign_refs():
    counters = {}
    for p in PARTS:
        counters[p["prefix"]] = counters.get(p["prefix"], 0) + 1
        p["ref"] = "%s%d" % (p["prefix"], counters[p["prefix"]])
        if p["bom"] and not p["lcsc"]:
            key = "CHAN" if p["value"].startswith("CH") else p["value"]
            p["lcsc"] = LCSC.get(key, "C466970" if key == "CHAN" else "")
            if not p["lcsc"]:
                raise SystemExit("sem codigo LCSC: %s %s" % (p["prefix"], p["value"]))
    return PARTS


assign_refs()
