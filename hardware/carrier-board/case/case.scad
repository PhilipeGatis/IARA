// ============================================================
// IARA carrier board - caixa de duas pecas (base + tampa)
// Placa 184 x 100 mm, 4 furos M3. Medidas tiradas de carrier.kicad_pcb.
//
// Eixos da caixa: x como na placa, y INVERTIDO (y = 0 e a borda dos bornes
// de canal / entrada AC, "frente"). A funcao P() converte coordenadas da
// placa (y para baixo, como no KiCad) para a caixa.
//
// Impressao: PETG ou ASA (ABS), 4 perimetros, 20% de preenchimento.
// A caixa NAO e certificada: o primario (127/220 V) fica a 6 mm do resto
// da placa por projeto, mas a caixa sozinha nao faz a protecao.
//
// view = "assembled" (conferir), "base" (imprime assim), "lid" (ja virada),
//        "exploded" (vista explodida)
// ============================================================
view = "assembled";
$fn = 48;

// ---- Placa ----
pcb_w = 184; pcb_h = 100; pcb_t = 1.6;
holes = [[3.5, 3.5], [180.5, 3.5], [3.5, 96.5], [96.5, 96.5]];   // coordenadas da placa
supports = [[131, 84], [181, 48], [145, 18]];                    // apoios sem parafuso
function P(x, y) = [x, pcb_h - y];

// ---- Caixa ----
wall = 2.5;       // parede
floor_t = 2.5;    // fundo
margin = 2.5;     // folga entre placa e parede
standoff = 6;     // altura sob a placa (sobra de pernas soldadas)
base_over = 13;   // quanto a parede da base passa acima da face da placa
head_room = 31;   // espaco livre acima da face da placa (fonte IRM: 27,5 + folga)
lid_t = 2.5;
lip_h = 3; lip_t = 1.2; lip_gap = 0.25;

// ---- Painel frontal (tampa): display, botao, logo ----
// Display TFT 2,8" ILI9341 (modulo vermelho comum, 240x320, com ou sem touch). CONFIRA com paquimetro e ajuste.
disp_c   = [36, 52];     // centro na placa (x, y)
disp_w   = 50.0;         // largura do modulo (eixo x)
disp_h   = 86.0;         // comprimento do modulo (eixo y)
disp_t   = 4.8;          // espessura do modulo ate a face do vidro (vidro + placa + componentes)
disp_win = [44.5, 59.0]; // janela visivel (area ativa + 0,8 mm de folga)
disp_win_dy = -9.0;      // a janela fica deslocada para a frente (lado oposto aos pinos, que ficam atras)
disp_clr = 0.4;          // folga do bolso
// Botao de painel (push button): furo de 12 mm e o padrao dos botoes metalicos de 12 mm
btn_c = [73, 52];
btn_d = 12.3;
// Logo: arquivo docs/logo.svg (gota da IARA), gravada na tampa e impressa tambem como pecinha para trocar de cor
logo_c = [94, 63];
logo_h = 30;             // altura da gota em mm
logo_depth = 0.8;
logo_fit = 0.15;         // folga da pecinha no rebaixo
logo_native_h = 101.6; logo_native_c = [88.37, 88.19];
module logo2d(h) { scale(h / logo_native_h) translate([-logo_native_c[0], -logo_native_c[1]]) import("../../../docs/logo.svg"); }
module wordmark2d() { text("IARA", size = 6.5, halign = "center", valign = "center", spacing = 1.25, font = "Liberation Sans:style=Bold"); }
module brand2d() { offset(r = -0.04) offset(r = 0.08) offset(r = -0.04) { logo2d(logo_h); translate([0, -logo_h / 2 - 5.5]) wordmark2d(); } }

in_w = pcb_w + 2 * margin;
in_h = pcb_h + 2 * margin;
out_w = in_w + 2 * wall;
out_h = in_h + 2 * wall;
pcb_z = floor_t + standoff;                 // face de baixo da placa
top_z = pcb_z + pcb_t;                      // face de cima da placa
base_top = top_z + base_over;               // junta base/tampa
lid_top = top_z + head_room + lid_t;        // topo da tampa

// origem: canto externo da caixa em (0,0); a placa fica deslocada de (wall+margin)
off = wall + margin;
module at_pcb(x, y, z = 0) { translate([off + x, off + (pcb_h - y), z]) children(); }

module rrect(w, h, r, t) {
    linear_extrude(t) offset(r) offset(-r) square([w, h]);
}

// recorte retangular numa parede, em coordenadas da placa (xa..xb) e altura relativa a face da placa
module cut_front(xa, xb, hz) {      // parede frontal (y da placa = 100)
    translate([off + xa, -1, top_z - 0.4]) cube([xb - xa, wall + margin + 2, hz + 0.4]);
}
module cut_back(xa, xb, hz) {       // parede de tras (y da placa = 0)
    translate([off + xa, out_h - wall - margin - 1, top_z - 0.4]) cube([xb - xa, wall + margin + 2, hz + 0.4]);
}
module cut_left(ya, yb, hz) {       // parede esquerda (x = 0)
    translate([-1, off + (pcb_h - yb), top_z - 0.4]) cube([wall + margin + 2, yb - ya, hz + 0.4]);
}

module base() {
    difference() {
        union() {
            // casca
            difference() {
                rrect(out_w, out_h, 3, base_top);
                translate([wall, wall, floor_t]) rrect(in_w, in_h, 1.5, base_top);
            }
            // postes dos furos M3
            for (h = holes) at_pcb(h[0], h[1], floor_t - 0.01) {
                difference() {
                    cylinder(d = 7.5, h = standoff + 0.01);
                    translate([0, 0, -0.1]) cylinder(d = 2.6, h = standoff + 0.2);   // M3 autoatarraxante (ou inserto M3 com d = 4,0)
                }
            }
            // apoios sem parafuso
            for (s = supports) at_pcb(s[0], s[1], floor_t - 0.01) cylinder(d = 6, h = standoff + 0.01);
            // argola do colar de plastico (alivio de tracao do cabo AC), por fora da parede frontal
            // (uma para a entrada AC e outra para a saida do canister)
            for (cx = [168, 150]) translate([off + cx - 7, -4, 0]) {
                difference() {
                    cube([14, 4.01, 10]);
                    translate([3, -1, 3.2]) cube([8, 6, 3]);
                }
            }
        }
        // bornes dos canais (frente)
        cut_front(14.5, 94.5, 11.5);
        // entrada AC + saida do canister (frente): dois bornes de 3 polos lado a lado
        cut_front(141.5, 178.5, 12);
        // borne CH9 + cabo do display (tras)
        cut_back(8, 50, 11.5);
        // USB-C (tras): corpo 10,6 de largura, plugue maior
        translate([off + 125 - 7, out_h - wall - margin - 1, top_z - 1.2]) cube([14, wall + margin + 2, 7.5]);
        // passagem de cabos dos sensores (esquerda)
        cut_left(33, 39, 6);
        cut_left(43, 49, 6);
    }
}

// Bolso: parede de 1,6 mm em tres lados (o lado dos pinos fica aberto, por onde o modulo desliza),
// com um trilho em L nos lados maiores que segura a placa do display contra o vidro.
module display_pocket() {
    iw = disp_w + 2 * disp_clr; ih = disp_h + 2 * disp_clr; wt = 1.6; hh = disp_t + 1.4;
    // pinos do lado de +y da placa = lado de tras da caixa (case y maior)
    difference() {
        translate([-iw / 2 - wt, -ih / 2 - wt, 0]) cube([iw + 2 * wt, ih + 2 * wt, hh + 0.05]);
        translate([-iw / 2, -ih / 2, 1.4]) cube([iw, ih + wt + 0.2, hh - 1.4 + 0.2]);                       // espaco do modulo + saida dos pinos (y+)
        translate([-iw / 2 + 1.2, -ih / 2, -0.1]) cube([iw - 2.4, ih + wt + 0.2, 1.6]);          // vao sob o modulo (sobra o trilho de 1,2 mm)
    }
}

module lid() {
    union() {
        lid_body();
        at_pcb(disp_c[0], disp_c[1], lid_top - lid_t - disp_t - 1.4) display_pocket();
    }
}

module lid_body() {
    difference() {
        union() {
            // tampa
            translate([0, 0, base_top]) rrect(out_w, out_h, 3, lid_t + (lid_top - lid_t - base_top));
            // labio que entra na base
            translate([wall + lip_gap, wall + lip_gap, base_top - lip_h])
                linear_extrude(lip_h + 0.01) difference() {
                    offset(1.5) offset(-1.5) square([in_w - 2 * lip_gap, in_h - 2 * lip_gap]);
                    translate([lip_t, lip_t]) offset(1.5) offset(-1.5) square([in_w - 2 * lip_gap - 2 * lip_t, in_h - 2 * lip_gap - 2 * lip_t]);
                }
            // tubos de parafuso: da tampa ate a face da placa
            for (h = holes) at_pcb(h[0], h[1], top_z) cylinder(d = 7.5, h = lid_top - top_z);
            // guias de botao: tubo ate 3 mm acima do botao
            for (b = [[104, 12], [104, 22]]) at_pcb(b[0], b[1], top_z + 5) cylinder(d = 6, h = lid_top - top_z - 5);
        }
        // miolo oco da tampa
        translate([wall, wall, base_top - lip_h - 0.01 + 0.0]) {}
        // interior: remove tudo acima da junta, menos tubos (feitos por difference abaixo)
        difference() {
            translate([wall + lip_gap + lip_t, wall + lip_gap + lip_t, base_top])
                rrect(in_w - 2 * (lip_gap + lip_t), in_h - 2 * (lip_gap + lip_t), 1, lid_top - lid_t - base_top);
            for (h = holes) at_pcb(h[0], h[1], top_z) cylinder(d = 7.5, h = lid_top - top_z);
            for (b = [[104, 12], [104, 22]]) at_pcb(b[0], b[1], top_z + 5) cylinder(d = 6, h = lid_top - top_z - 5);
        }
        // furo do parafuso (passante) e cabeca embutida
        for (h = holes) at_pcb(h[0], h[1], top_z - 0.1) {
            cylinder(d = 3.4, h = lid_top - top_z + 1);
            translate([0, 0, lid_top - top_z - 1.5]) cylinder(d = 6.4, h = 3);
        }
        // acesso ao BOOT e RESET com clipe
        for (b = [[104, 12], [104, 22]]) at_pcb(b[0], b[1], top_z + 4) cylinder(d = 2.4, h = lid_top - top_z + 1);
        // ventilacao sobre a fonte IRM-30 (x 108..178, y 27..67 da placa)
        for (i = [0 : 15]) at_pcb(112 + i * 4, 62, lid_top - lid_t - 0.5) translate([-0.8, 0, 0]) cube([1.6, 28, lid_t + 1]);
        // janela do display (chanfro de 45 graus para fora, deixa o vidro mais visivel)
        at_pcb(disp_c[0], disp_c[1] + 0, lid_top - lid_t - 0.1) translate([0, disp_win_dy, 0]) {
            translate([-disp_win[0] / 2, -disp_win[1] / 2, 0]) cube([disp_win[0], disp_win[1], lid_t + 0.2]);
        }
        // botao de painel
        at_pcb(btn_c[0], btn_c[1], lid_top - lid_t - 0.1) cylinder(d = btn_d, h = lid_t + 0.2);
        // logo e nome gravados (a pecinha encaixa aqui)
        at_pcb(logo_c[0], logo_c[1], lid_top - logo_depth) linear_extrude(logo_depth + 0.1) brand2d();
        // aviso de tensao
        translate([off + 175, off + 8, lid_top - 0.6]) linear_extrude(1) text("127/220 V", size = 3.2, halign = "center", font = "Liberation Sans:style=Bold");
        // recortes das paredes da base que passam pela tampa (borda dos bornes ate a junta)
    }
}

// ---- Dummy da placa para conferir o encaixe ----
module pcb_dummy() {
    color("seagreen") at_pcb(0, pcb_h, pcb_z) cube([pcb_w, pcb_h, pcb_t]);
    color("dimgray") at_pcb(107.7, 66.8, top_z + 3.5) cube([70.1, 39.6, 24]);          // IRM-30-12
    color("limegreen") {
        at_pcb(16, 99.3, top_z) cube([76.5, 9, 10]);                                     // bornes de canal
        at_pcb(160.3, 100.6, top_z) cube([16.5, 11.1, 10]);                              // borne AC de entrada (3 polos)
        at_pcb(142.2, 100.6, top_z) cube([16.5, 11.1, 10]);                              // borne de saida do canister (3 polos)
        at_pcb(16, 9.3, top_z) cube([8, 9, 8.5]);  at_pcb(48.2, 9.3, top_z) cube([11.6, 9, 8.5]);
    }
    color("silver") at_pcb(119.7, 9.3, top_z) cube([10.6, 9.5, 3.3]);                    // USB-C
    color("tomato") at_pcb(131.0, 78.3, top_z) cube([25, 5.5, 20.5]);                    // SSR do canister (Omron G3MB)
    color("steelblue") at_pcb(161.7, 73.7, top_z) cube([16, 5.6, 17]);                  // varistor
    color("gold") at_pcb(60, 26.2, top_z) cube([48, 41, 3]);                             // ESP32
    color("gainsboro") { at_pcb(2.2, 78.5, top_z) cylinder(d = 0.1, h = 0.1); at_pcb(2.2, 78.5, top_z) cube([13.6, 11, 10.5]); at_pcb(60.8, 19.5, top_z) cube([12.4, 9, 10.5]); }
}

graphite = "#2a313a";
teal = "#2dd4bf";
module inlay_placed() { at_pcb(logo_c[0], logo_c[1], lid_top - logo_depth) linear_extrude(logo_depth - 0.1) offset(delta = -logo_fit) brand2d(); }

if (view == "assembled") {
    color(graphite) base();
    pcb_dummy();
    color(graphite, 0.55) lid();
    color(teal) inlay_placed();
} else if (view == "exploded") {
    color(graphite) base();
    pcb_dummy();
    translate([0, 0, 45]) { color(graphite) lid(); color(teal) inlay_placed(); }
} else if (view == "cutaway") {
    // montada, com a metade da tampa removida para ver a placa dentro
    color(graphite) base();
    pcb_dummy();
    difference() {
        union() { color(graphite) lid(); color(teal) inlay_placed(); }
        translate([-1, -1, top_z - 5]) cube([out_w * 0.55, out_h + 2, 80]);
    }
} else if (view == "top") {
    color(graphite) lid(); color(teal) inlay_placed();
} else if (view == "inlay") {
    linear_extrude(logo_depth - 0.1) offset(delta = -logo_fit) brand2d();
} else if (view == "base") {
    base();
} else if (view == "lid") {
    // virada com o topo para baixo (imprime sem suporte)
    translate([0, out_h, lid_top]) rotate([180, 0, 0]) lid();
}
