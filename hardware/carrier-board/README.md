# IARA carrier board (v0.4)

Placa única do módulo de TPA + 5 canais de dosagem: liga-se **127/220 V AC** na entrada e a placa gera 12 V, 5 V e 3,3 V. O ESP32-S3 vai soldado na placa (sem DevKit), com USB-C para gravar e ver logs.

Branch de trabalho: `pcb/integrated-ac-esp32` (o estado anterior, com a DevKit em soquete e 12 V externo, está em `pcb/carrier-board-snapshot`).

## Resumo

| Item | Valor |
|---|---|
| Dimensões | 184 × 100 mm, 4 camadas (F.Cu, GND, +3V3, B.Cu), FR-4 1,6 mm |
| Entrada | 127/220 V AC (85–305 Vac), borne de parafuso 5,08 mm de 3 polos (fase, neutro, terra) |
| Saída do canister | SSR Omron G3MB-202P na placa (5 V, 2 A, zero-cross, segue a tensão da entrada), fusível T2A e borne de 3 polos (terra, neutro, fase chaveada) para a tomada brasileira da caixa |
| Fonte | Mean Well **IRM-30-12** (30 W, 12 V 2,5 A, classe II, 4,2 kVac), LCSC C193294 |
| Carga de pico | ~1,6 A: uma bomba (0,4 A) + uma solenoide (suposto até 1 A) + lógica (~0,2 A), sempre um canal por vez |
| 5 V | AP63205 (buck) a partir dos 12 V |
| 3,3 V | AP63203 (buck) a partir dos 5 V, 1000 µF junto ao ESP32 |
| MCU | ESP32-S3-WROOM-1-N8 soldado, antena para fora da borda superior |
| USB | USB-C nativo (GPIO19/20) + ESD USBLC6, BOOT e RESET na placa |
| Sensor | LM75BD (temperatura da placa) no I2C |
| Proteção de rede | Fusível T3,15 A 250 V soldado (selado), varistor 14D471K, TVS SMBJ15A nos 12 V |

## Segurança de rede

- Redes `AC_L_IN`, `AC_L`, `AC_N` roteadas à mão (`route_mains()` em `tools/route.py`), trilha de 1,2 mm.
- Regra `carrier.kicad_dru`: rede AC a pelo menos **6 mm** de qualquer rede de baixa tensão.
- Região primária (`circuit.PRIMARY`) sem cobre de baixa tensão, com halo de 6 mm, e **rasgo fresado** de 1 mm (`circuit.SLOT`) entre a faixa primária e o resto.
- As distâncias **não foram validadas** contra a IEC 62368-1: quem fizer a validação precisa ser qualificado.
- O fusível é soldado: trocar exige retrabalho da placa.

## Como gerar tudo

Todo o projeto sai de `tools/circuit.py` (fonte única da lista de peças e ligações).

```sh
python3 tools/gen_sch.py                       # esquemático
kicad-cli sch export netlist -o carrier.net carrier.kicad_sch
python3 tools/check_netlist.py carrier.net     # confere as ligações
JAVA=/opt/homebrew/opt/openjdk/bin/java sh tools/build_pcb.sh ~/tools/freerouting/freerouting-2.6.0.jar   # posiciona e roteia
python3 tools/export_fab.py                    # Gerbers, BOM, CPL em fab/
python3 tools/export_3d.py                     # renders/ e 3d/carrier.step
```

Os scripts que usam `pcbnew` rodam com o Python do KiCad (`/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3`). O Freerouting 2.6.0 precisa de Java 25 (`brew install openjdk`); o 2.1.0 roda no Java 21, mas deixa dezenas de conexões abertas.

## Pendências antes de fabricar

1. Conferir a pinagem do IRM-30 contra a peça (o footprint `lib/carrier.pretty` foi montado espelhando o desenho "bottom view" do datasheet).
2. Passo de 5,08 mm do fusível Littelfuse 372 (C178794), código da chave táctil (C318884) e estoque do IRM-30-12 no fabricante.
3. Carga capacitiva máxima do IRM-30-12 não consta no datasheet: testar em protótipo (1000 µF no 3V3 e 470 µF no 12 V).
4. Corrente real da solenoide (o dimensionamento supõe até 1 A).
5. Validação das distâncias de isolação por profissional qualificado.
6. Firmware ainda é para ESP32 clássico (`platformio.ini`: `esp32dev`); a migração para S3 é outra tarefa, sem gravar o aparelho em uso.

## Caixa (impressao 3D)

`case/case.scad` (OpenSCAD) gera a base, a tampa e a pecinha do logo (`iara-case-base.stl`, `iara-case-lid.stl`, `iara-case-inlay.stl`).
A tampa tem janela para um display TFT de 2,8" (modulo ILI9341 de 50 x 86 mm, ligado pelo conector de 8 pinos da placa com um cabo dupont: VCC GND CS RESET DC SDI SCK LED), furo para botao de painel de 12 mm, ventilacao sobre a fonte e o logo da IARA (`docs/logo.svg`) gravado; a pecinha do logo imprime-se em outra cor e encaixa no rebaixo.
Fixacao: 4 parafusos M3 x 40 pelos furos da placa. Imprimir em PETG ou ASA. Medidas do display e do botao sao parametros no topo do arquivo: confirmar com paquimetro antes de imprimir a tampa.

### Saída AC do canister

O SSR do canister fica na placa (antes era um módulo externo). Fase fusível -> SSR G3MB-202P -> fusível T2A -> borne `AC OUT`; o neutro vem direto da entrada e o terra só passa da entrada para a saída. O LED de entrada do SSR (5 V) é acionado por um AO3400A, porque o G3MB exige 4 a 6 V e o GPIO é de 3,3 V.

Limites do G3MB-202P (datasheet da Omron, G3MB, 2003): 2 A de 25 °C até 80 °C com derating (cai para 1 A perto de 60 °C), carga mínima 0,1 A, isolação de 2,5 kV entre entrada e saída, que é isolação básica e não reforçada. A peça está marcada como fora de novos projetos em um catálogo antigo, então confirmar a disponibilidade com o fabricante da placa antes de pedir. Confirmar os códigos LCSC marcados `VERIFICAR` no BOM.
