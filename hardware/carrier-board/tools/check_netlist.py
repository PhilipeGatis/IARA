"""Project-specific checks on the exported netlist.

Run after `kicad-cli sch export netlist`. Each check states the rule it
enforces; a failure prints why and exits non-zero.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from sexpr import find, find1, parse  # noqa: E402

path = sys.argv[1]
tree = parse(open(path).read())
nets = {}
values = {}
for c in find(find1(tree, "components"), "comp"):
    values[find1(c, "ref")[1]] = find1(c, "value")[1]
for n in find(find1(tree, "nets"), "net"):
    name = find1(n, "name")[1].lstrip("/")
    nets[name] = {(find1(x, "ref")[1], find1(x, "pin")[1]) for x in find(n, "node")}

fails = []


def check(cond, msg):
    print(("OK   " if cond else "FAIL ") + msg)
    if not cond:
        fails.append(msg)


def refs(net):
    return {r for r, _ in nets.get(net, ())}


def pin_net(ref, pin):
    for name, nodes in nets.items():
        if (ref, pin) in nodes:
            return name
    return None


# 1. Reed is the only path from the CH7 PTC to the refill pump.
reed = [r for r, v in values.items() if v == "REED"][0]
ch7 = [r for r, v in values.items() if v.startswith("CH7 ")][0]
check(len(nets["REED_A"]) == 2 and reed in refs("REED_A"),
      "REED_A liga so o PTC do CH7 e o borne do reed: %s" % sorted(nets["REED_A"]))
check(pin_net(ch7, "1") == "CH7_POS" and pin_net(reed, "2") == "CH7_POS",
      "o +12V do recalque (%s.1) so chega pelo reed (%s.2)" % (ch7, reed))
check(not (refs("+12V") & refs("CH7_POS")),
      "nenhum componente liga +12V direto ao CH7_POS")

# 2. Every gate has a pull-down and a series resistor.
for n in range(1, 9):
    g = "CH%d_G" % n
    rs = [r for r in refs(g) if r.startswith("R")]
    pd = [r for r in rs if values[r] == "10k" and r in refs("GND")]
    check(len(pd) == 1, "%s tem pull-down 10k para GND" % g)
    check(any(r in refs("CH%d_CTL" % n) for r in rs), "%s tem resistor serie vindo do GPIO" % g)

# 3. GPIO map on the ESP32-S3-WROOM-1 module (pin number -> GPIO).
MOD_GPIO = {4: 4, 5: 5, 6: 6, 7: 7, 8: 15, 9: 16, 10: 17, 11: 18, 12: 8, 13: 19, 14: 20,
            15: 3, 16: 46, 17: 9, 18: 10, 19: 11, 20: 12, 21: 13, 22: 14, 23: 21, 24: 47,
            25: 48, 26: 45, 27: 0, 28: 35, 29: 36, 30: 37, 31: 38, 32: 39, 33: 40, 34: 41,
            35: 42, 36: 44, 37: 43, 38: 2, 39: 1}
mod = [r for r, v in values.items() if v.startswith("ESP32-S3-WROOM-1")][0]
gpio = {}
for pin, g in MOD_GPIO.items():
    net = pin_net(mod, str(pin))
    if net and not net.startswith("unconnected"):
        gpio[g] = net
print("     mapa GPIO -> rede:", ", ".join("GPIO%d=%s" % kv for kv in sorted(gpio.items())))
for strap in (3, 45, 46):
    check(strap not in gpio, "GPIO%d (strapping) livre" % strap)
check(gpio.get(0) == "BOOT", "GPIO0 so no botao BOOT (strapping)")
for psram in (35, 36, 37):
    check(psram not in gpio, "GPIO%d (PSRAM octal) livre" % psram)
check(gpio.get(19) == "USB_DM" and gpio.get(20) == "USB_DP", "GPIO19/20 = D-/D+ do USB nativo")
check(pin_net(mod, "1") == "GND" and pin_net(mod, "2") == "+3V3", "modulo: GND no pino 1, 3V3 no pino 2")
check(pin_net(mod, "3") == "EN", "EN no pino 3, com pull-up e RC")
check(any(values[r] == "AP63203WU" for r in refs("+3V3")), "3,3 V vem do AP63203WU")
check(len(refs("+5V_DK")) == 0, "nao sobrou rede +5V_DK da DevKit")

# 3b. Mains. L, N and the fused line reach only the AC parts; the module's
# output reaches nothing on the primary side.
AC_PARTS = {"AC IN", "AC OUT", "T3.15A 250V", "T2A 250V", "14D471K", "IRM-30-12", "G3MB-202P DC5"}
for net in ("AC_L_IN", "AC_L", "AC_N", "AC_SW", "AC_OUT", "PE"):
    check({values[r] for r in refs(net)} <= AC_PARTS, "%s so toca pecas do lado da rede" % net)
check({values[r] for r in refs("AC_L")} == {"T3.15A 250V", "14D471K", "IRM-30-12", "G3MB-202P DC5"},
      "AC_L (depois do fusivel) liga fusivel, varistor, modulo e SSR")
iso = {r for r in values if values[r] == "IRM-30-12"}   # the isolation barrier itself
check(not ((refs("AC_L") | refs("AC_N")) & (refs("+12V") | refs("GND")) - iso),
      "so o modulo isolado liga a rede ao lado de 12 V / GND")
check(any(values[r] == "SS34" for r in refs("VBUS") & refs("+5V")), "VBUS entra no +5V so pelo SS34")
check(any(values[r] == "LM75BD" for r in refs("I2C_SDA")), "sensor de temperatura LM75BD no I2C (0x48)")

# 4. Inputs from outside the box are clamped.
for net in ("FLOAT", "US_RX", "REED_DIV"):
    check(any(values[r] == "BAT54S" for r in refs(net)), "%s tem clamp BAT54S" % net)

# 5. Every channel has flyback and PTC.
for n in range(1, 9):
    pos, neg = "CH%d_POS" % n, "CH%d_NEG" % n
    check(any(values[r] == "SS34" for r in refs(pos) & refs(neg)), "CH%d tem flyback" % n)

# 6. Heartbeat: pump +12V only through the P-MOSFET, gated by a capacitor-coupled pulse.
ptcs = [r for r, v in values.items() if v.startswith("PTC")]
check(all(pin_net(r, "1") == "+12V_PUMP" for r in ptcs), "todos os PTCs dos canais saem do +12V_PUMP")
pfet = [r for r, v in values.items() if v == "AO4407A"][0]
check(pin_net(pfet, "1") == "+12V" and pin_net(pfet, "5") == "+12V_SW", "AO4407A liga +12V -> +12V_SW")
check(refs("+12V") & refs("+12V_SW") == {pfet}, "so o AO4407A une +12V e +12V_SW")
check(not (refs("+12V") & refs("+12V_PUMP")), "nada liga +12V direto no +12V_PUMP")
pshunt = [r for r, v in values.items() if v == "0.05R 1W"][0]
check(refs("+12V_SW") & refs("+12V_PUMP") == {pshunt} | {r for r in refs("+12V_SW") & refs("+12V_PUMP") if values[r] == "INA219AIDR"},
      "toda a corrente das bombas passa pelo shunt de 0,05R")
pmon = [r for r in refs("+12V_SW") if values[r] == "INA219AIDR"]
check(len(pmon) == 1 and pin_net(pmon[0], "8") == "+12V_SW" and pin_net(pmon[0], "7") == "+12V_PUMP"
      and pin_net(pmon[0], "2") == "+3V3" and pin_net(pmon[0], "1") == "GND",
      "INA219 das bombas le o shunt, endereco 0x41")
check(gpio.get(14) == "HB" and gpio.get(21) == "PUMP_SENSE", "GPIO14 = HB, GPIO21 = PUMP_SENSE")
hb_r = refs("HB_R")
check(len(hb_r) == 2 and all(values[r] in ("100R", "1uF") for r in hb_r),
      "HB chega ao retificador so por capacitor (nivel DC nao passa)")
check(any(values[r] == "470k" for r in refs("HB_DC") & refs("GND")), "HB_DC descarrega por 470k")

# 7. Channel 9 H-bridge: off at boot, fed from the heartbeat-gated rail, current measured.
drv = [r for r, v in values.items() if v == "DRV8871DDAR"][0]
ina = [r for r in refs("CH9_A") if values[r] == "INA219AIDR"][0]
check(gpio.get(47) == "CH9_A_CTL" and gpio.get(48) == "CH9_B_CTL", "GPIO47 = CH9 IN1, GPIO48 = CH9 IN2")
for net in ("CH9_IN1", "CH9_IN2"):
    check(any(values[r] == "10k" for r in refs(net) & refs("GND")), "%s tem pull-down (ponte parada no boot)" % net)
vm_ptc = [r for r in refs("CH9_VM") if values[r].startswith("PTC")]
check(pin_net(drv, "5") == "CH9_VM" and len(vm_ptc) == 1 and pin_net(vm_ptc[0], "1") == "+12V_PUMP",
      "DRV8871 VM vem do +12V_PUMP por PTC (heartbeat corta o canal 9)")
shunt = [r for r, v in values.items() if v.startswith("0.5R")][0]
check({pin_net(shunt, "1"), pin_net(shunt, "2")} == {"CH9_OUT1", "CH9_A"}
      and pin_net(ina, "8") == "CH9_OUT1" and pin_net(ina, "7") == "CH9_A",
      "INA219 le o shunt em serie com a saida A")
check(pin_net(ina, "1") == "GND" and pin_net(ina, "2") == "GND", "INA219 no endereco 0x40 (RTC PCF8563 fica em 0x51)")

# 8. No single-pin nets.
lonely = [n for n, nodes in nets.items() if len(nodes) < 2 and not n.startswith("unconnected")]
check(not lonely, "nenhuma rede com um pino so: %s" % lonely)

print("\n%d falha(s)" % len(fails))
sys.exit(1 if fails else 0)
