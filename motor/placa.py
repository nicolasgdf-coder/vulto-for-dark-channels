# -*- coding: utf-8 -*-
"""Desenha as cenas na placa de vídeo (OpenGL 3.3, serve em qualquer placa dos últimos 12 anos).
Sem placa que sirva, quem desenha é o processador, em motor3d.py: demora mais, mas o vídeo sai."""
import os

import numpy as np
from PIL import Image

try:
    import moderngl
except ImportError:
    moderngl = None

FIO = np.dtype([("p", "3f4"), ("n", "3f4"), ("c", "4u1"), ("u", "2f2")])  # 32 bytes por ponta de triângulo
SOMBRA = 3072
SSAA = 4 / 3

_VERTICE = """#version 330
uniform mat3 uR; uniform vec3 uOlho; uniform vec2 uF;
in vec3 p; in vec3 n; in vec4 c; in vec2 u;
out vec3 vP; out vec3 vN; out vec2 vU; flat out vec4 vC;
void main() {
  vec3 v = uR * (p - uOlho);
  vP = p; vN = n; vU = u; vC = c;
  gl_Position = vec4(v.x * uF.x, v.y * uF.y, -v.z * 1.003339 - .1001669, -v.z);
}"""

_SOMBRA_V = """#version 330
uniform mat3 uLR; uniform vec3 uLC; uniform float uAlc;
in vec3 p;
void main() { vec3 q = uLR * (p - uLC); gl_Position = vec4(q.xy / uAlc, -q.z / 8., 1.); }"""

_GEO_F = """#version 330
uniform vec3 uOlho; uniform mat3 uR;
in vec3 vP; in vec3 vN; in vec2 vU; flat in vec4 vC;
out vec4 o;
void main() {
  vec3 n = normalize(vN); if (dot(n, vP - uOlho) > 0.) n = -n;
  vec3 v = uR * (vP - uOlho);
  o = vec4(uR * n, -v.z);
}"""

_TELA_V = """#version 330
in vec2 q; out vec2 uv;
void main() { uv = q * .5 + .5; gl_Position = vec4(q, 0., 1.); }"""

# cantos e encontros de peças ficam mais escuros, como na vida real
_CANTOS_F = """#version 330
uniform sampler2D uGeo; uniform vec2 uF; uniform vec2 uPasso;
in vec2 uv; out float o;
float ruido(vec2 x) { return fract(52.9829189 * fract(dot(x, vec2(.06711056, .00583715)))); }
void main() {
  vec4 g = texture(uGeo, uv);
  if (g.w <= 0.) { o = 1.; return; }
  vec3 v = vec3((uv * 2. - 1.) * g.w / uF, -g.w), n = g.xyz;
  float a = 0., gira = ruido(gl_FragCoord.xy) * 6.2832;
  for (int i = 0; i < 16; i++) {
    float k = (float(i) + .5) / 16., an = gira + float(i) * 2.39996, r = mix(.012, .17, k * k);
    float z = sqrt(1. - k);
    vec3 t = normalize(abs(n.y) < .9 ? cross(n, vec3(0., 1., 0.)) : cross(n, vec3(1., 0., 0.))), b = cross(n, t);
    vec3 s = v + (t * cos(an) * sqrt(k) + b * sin(an) * sqrt(k) + n * max(z, .15)) * r;
    vec2 w = s.xy * uF / -s.z * .5 + .5;
    float d = texture(uGeo, w).w, dif = -s.z - d;
    if (d > 0. && dif > .004) a += smoothstep(1., 0., (dif - .02) / .20);
  }
  o = 1. - a / 16.;
}"""

_BORRAR_F = """#version 330
uniform sampler2D uTex; uniform sampler2D uGeo; uniform vec2 uDir;
in vec2 uv; out float o;
void main() {
  float z = texture(uGeo, uv).w, s = 0., p = 0.;
  for (int i = -3; i <= 3; i++) {
    vec2 w = uv + uDir * float(i);
    float k = exp(-float(i * i) * .16) * exp(-abs(texture(uGeo, w).w - z) * 26.);
    s += texture(uTex, w).r * k; p += k;
  }
  o = s / max(p, 1e-4);
}"""

# desenho que a luz faz ao passar pela água. Uma textura que se repete, refeita a cada quadro
_AGUA_F = """#version 330
uniform float uT; in vec2 uv; out float o;
const float N = 7.;
vec2 ponto(vec2 c) { c = mod(c, N); vec2 h = fract(sin(vec2(dot(c, vec2(127.1, 311.7)), dot(c, vec2(269.5, 183.3)))) * 43758.5453); return .5 + .42 * sin(uT * (.55 + h * .5) + 6.2832 * h); }
float rede(vec2 x) {
  vec2 c = floor(x), f = fract(x); float a = 9., b = 9.;
  for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
    vec2 g = vec2(float(i), float(j)); float d = length(g + ponto(c + g) - f);
    if (d < a) { b = a; a = d; } else if (d < b) b = d;
  }
  return b - a;
}
void main() {
  vec2 x = uv * N; x += .22 * sin(x.yx * 6.2832 * 2. / N + uT * .7);
  float r = exp(-rede(x) * 9.) + .45 * exp(-rede(x.yx + 3.3) * 14.);
  o = min(1., r);
}"""

_COR_F = """#version 330
uniform vec3 uOlho; uniform mat3 uLR; uniform vec3 uLC; uniform float uAlc; uniform vec2 uTam; uniform float uT;
uniform sampler2D uSombra; uniform sampler2DShadow uSombraC; uniform sampler2D uCantos; uniform sampler2D uRede;
uniform int uNA; uniform vec3 uAc[3]; uniform vec3 uAm[3]; uniform vec4 uAcor[3]; uniform int uTransp;
in vec3 vP; in vec3 vN; in vec2 vU; flat in vec4 vC;
out vec4 o;

float h1(vec3 p) { p = fract(p * .3183099 + .1); p *= 17.; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float nv(vec3 x) {
  vec3 i = floor(x), f = fract(x); f = f * f * (3. - 2. * f);
  return mix(mix(mix(h1(i), h1(i + vec3(1, 0, 0)), f.x), mix(h1(i + vec3(0, 1, 0)), h1(i + vec3(1, 1, 0)), f.x), f.y),
             mix(mix(h1(i + vec3(0, 0, 1)), h1(i + vec3(1, 0, 1)), f.x), mix(h1(i + vec3(0, 1, 1)), h1(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}
float ruido(vec2 x) { return fract(52.9829189 * fract(dot(x, vec2(.06711056, .00583715)))); }

// o que se vê refletido: teto claro, parede quente, chão de madeira e a janela por onde entra a luz
vec3 reflexo(vec3 d, float rug) {
  vec3 c = mix(vec3(.30, .20, .13), vec3(.62, .60, .58), smoothstep(-.35, .75, d.y));
  vec3 w = uLR * d;
  if (w.z > 0.) {
    vec2 q = abs(w.xy / w.z); float b = .02 + rug * .55;
    float j = (1. - smoothstep(.30 - b * .5, .30 + b, q.x)) * (1. - smoothstep(.42 - b * .5, .42 + b, q.y));
    j *= mix(smoothstep(.012, .012 + b, min(q.x, abs(q.y - .06))) * .85 + .15, 1., min(1., rug * 2.));
    c += vec3(3.4, 3.2, 2.85) * j * (1. - rug * .55);
  }
  return c;
}

float sombra(vec3 p, vec3 n, float lam) {
  vec3 q = uLR * (p + n * .016 - uLC); vec2 s = q.xy / uAlc * .5 + .5; float z = -q.z / 16. + .5 - .0004 - .0009 * (1. - lam);
  if (any(lessThan(s, vec2(.01))) || any(greaterThan(s, vec2(.99)))) return 1.;
  float gira = ruido(gl_FragCoord.xy) * 6.2832, som = 0., n1 = 0.;
  for (int i = 0; i < 10; i++) {
    float an = gira + float(i) * 2.39996, r = sqrt((float(i) + .5) / 10.) * .014;
    float d = texture(uSombra, s + vec2(cos(an), sin(an)) * r).r;
    if (d < z) { som += z - d; n1 += 1.; }
  }
  if (n1 < .5) return 1.;
  float abre = clamp(som / n1 * 16. * .055, .0010, .0125), v = 0.;
  for (int i = 0; i < 20; i++) {
    float an = gira + float(i) * 2.39996, r = sqrt((float(i) + .5) / 20.) * abre;
    v += texture(uSombraC, vec3(s + vec2(cos(an), sin(an)) * r, z));
  }
  return v / 20.;
}

vec3 paraTela(vec3 c) { c = mix(c, .62 + .38 * (1. - exp(-(c - .62) / .38)), step(.62, c)); return pow(max(c, 0.), vec3(1. / 2.2)); }

void main() {
  vec3 d = vP - uOlho; float dist = length(d); d /= dist;
  vec3 n = normalize(vN); if (dot(n, d) > 0.) n = -n;
  vec3 L = vec3(uLR[0][2], uLR[1][2], uLR[2][2]);

  if (uTransp == 1) {  // vidro, superfície da água, bolhas
    float a = vC.a, f = 1. - abs(dot(n, d)); vec3 c = vC.rgb;
    if (vU.x > 1.5) {
      vec2 w = vP.xz; float t = uT;
      n = normalize(n + vec3(cos(w.x * 31. + t * 2.6) + cos(w.y * 43. - t * 1.9), 0., sin(w.y * 37. + t * 2.2) + sin(w.x * 23. - t * 1.4)) * .045);
      f = 1. - abs(dot(n, d)); float F = .03 + .97 * pow(f, 5.);
      vec3 r = paraTela(reflexo(reflect(d, n), .05)); a = mix(a, .95, F * .75); c = mix(c, r, clamp(F * 1.5, 0., .85));
    } else if (vU.x > .5) {
      a = min(.85, a * (.5 + 5. * f * f * f));
      vec3 r = reflexo(reflect(d, n), .03); float b = max(r.r - .75, 0.); c = mix(c, vec3(1.), min(1., b)); a = max(a, min(.92, b * .34 * (.35 + f)));
    }
    o = vec4(c, a); return;
  }

  int m = int(vC.a * 255. + .5);
  vec3 cor = pow(vC.rgb, vec3(2.2));
  if (m == 3) { o = vec4(vC.rgb, 1.); return; }
  float ndv = max(-dot(n, d), 0.), rug = .72, brilho = .25, passa = 0., pele = 0., pelo = 0., oc = 1.;

  if (m == 1) {  // madeira: veios, e cada tábua do chão num tom
    bool chao = vP.y < .02 && n.y > .5;
    vec3 q = chao ? vec3(vP.x * 34., 0., vP.z * 2.6) : vec3(vP.x * 2.6, vP.y * 36., vP.z * 30.);
    float tab = chao ? h1(vec3(floor((vP.x + 5.) / .46), 3., floor(vP.z * .8 + h1(vec3(floor((vP.x + 5.) / .46), 1., 7.)) * 5.))) : .5;
    float v = nv(q + tab * 19.) * .6 + nv(q * vec3(2.1, 2.3, 2.2) + 7.) * .4, fio = nv(q * vec3(.35, .5, .4) + 3. + v * 1.6);
    cor *= .74 + .30 * v + .20 * smoothstep(.25, .8, fio) + .16 * (tab - .5); rug = chao ? .34 : .42 + .2 * v; brilho = chao ? .55 : .5;
  } else if (m == 2) { rug = .16; brilho = 1.; }
  else if (m == 4) {  // escamas
    vec2 e = vec2(vU.x * 13., vU.y * 22.); float li = floor(e.x); e.y += mod(li, 2.) * .5;
    vec2 f = vec2(fract(e.x), fract(e.y) - .5); float r = length(vec2(f.x - .15, f.y * 1.15));
    float forte = smoothstep(.62, .30, vU.x) * smoothstep(-1., -.8, vU.x);
    float bor = smoothstep(.50, .66, r);
    cor *= 1. - forte * .26 * bor; cor *= 1. + forte * .22 * smoothstep(.45, .0, r);
    n = normalize(n + forte * (r < .62 ? 1. : -.4) * vec3(f.x - .4, f.y, f.x - .4) * .16);
    vec3 iris = .5 + .5 * cos(6.2832 * (ndv * .9 + vU.x * .25 + vec3(.0, .33, .60)));
    cor = mix(cor, cor * (.72 + .62 * iris), .30 * forte); rug = .24; brilho = 1.; passa = .10;
  } else if (m == 5) {  // nadadeira: raios finos, ponta mais clara, deixa a luz passar
    float raio = abs(fract(vU.y * 9. + .02 * sin(vU.x * 9.)) - .5) * 2.;
    cor *= .74 + .42 * smoothstep(.05, .45, raio) * (.55 + .45 * vU.x); cor = mix(cor * .86, cor * 1.18 + .02, smoothstep(.15, 1., vU.x));
    rug = .4; brilho = .5; passa = .55;
  } else if (m == 6) { float a = nv(vP * 420.), b = nv(vP * vec3(160., 160., 190.)); cor *= .74 + .34 * a + .20 * b; n = normalize(n + (vec3(nv(vP * 300. + 5.), .5, nv(vP * 300. + 11.)) - .5) * .45); rug = .85; brilho = .12; }
  else if (m == 7) { float a = nv(vP * vec3(70., 70., 1.)) * .5 + nv(vP * vec3(210., 210., 1.)) * .5; cor *= .965 + .07 * a; n = normalize(n + vec3(a - .5, nv(vP * 90.) - .5, 0.) * .05); rug = .9; brilho = .06; }
  else if (m == 8) { float v = nv(vP * vec3(60., 9., 60.)); cor *= .74 + .46 * v; passa = .6; rug = .38; brilho = .55; }
  else if (m == 9) { pele = 1.; rug = .52; brilho = .38; }
  else if (m == 10) { vec3 q = vP * 330.; cor *= .90 + .16 * nv(q) + .04 * sin(q.x) * sin(q.y); pelo = 1.; rug = .95; brilho = .05; }
  else if (m == 11) { float a = nv(vP * 46.) * .6 + nv(vP * 130.) * .4; cor *= .66 + .62 * a; n = normalize(n + (vec3(a, nv(vP * 60. + 4.), nv(vP * 60. + 9.)) - .5) * .5); rug = .7; brilho = .25; }

  oc = texture(uCantos, gl_FragCoord.xy / uTam).r;
  float nl = dot(n, L), lam = max(nl, 0.);
  float meia = mix(lam, max((nl + .35) / 1.35, 0.) * .92, pele);  // na pele a luz não corta seco
  float som = meia > 0. ? sombra(vP, n, lam) : 0.;
  vec3 q = uLR * (vP - uLC); float fo = max(0., 1. - max(0., length(q.xy) - 1.) / 2.6); fo = .50 + .50 * fo * fo * (3. - 2. * fo);

  float luzAgua = 1.; vec3 veu = vec3(0.); float some = 0.;
  for (int i = 0; i < uNA; i++) {  // dentro do aquário: rede de luz, raios e a água engolindo a cor com a distância
    vec3 a = (uAc[i] - uAm[i] - uOlho) / d, b = (uAc[i] + uAm[i] - uOlho) / d, lo = min(a, b), hi = max(a, b);
    float t0 = max(max(lo.x, lo.y), max(lo.z, 0.)), t1 = min(min(hi.x, hi.y), min(hi.z, dist));
    vec3 w = abs(vP - uAc[i]) - uAm[i]; float topo = uAc[i].y + uAm[i].y;
    if (max(w.x, max(w.y, w.z)) < .012) {
      vec2 u = (vP.xz - L.xz / L.y * (vP.y - topo)) * 1.5; float r = texture(uRede, u).r;
      luzAgua = (.72 + 1.75 * r * r + .35 * r) * mix(1., .82, clamp((topo - vP.y) * 1.3, 0., 1.));
    }
    if (t1 > t0) {
      float cam = t1 - t0, k = 1. - pow(1. - uAcor[i].a, 2. * cam / (uAm[i].z * 2.)), g = 0., ini = ruido(gl_FragCoord.xy + 17.);
      for (int j = 0; j < 6; j++) { vec3 s = uOlho + d * (t0 + cam * (float(j) + ini) / 6.); g += texture(uRede, (s.xz - L.xz / L.y * (s.y - topo)) * .8 + .37).r * smoothstep(-.1, .55, (s.y - uAc[i].y) / uAm[i].y + .6); }
      vec3 ca = pow(uAcor[i].rgb, vec3(2.2)) * (.80 + .20 * clamp((vP.y - uAc[i].y) / uAm[i].y, -1., 1.));
      veu = mix(veu, ca + vec3(.95, 1., .92) * pow(g / 6., 1.6) * .42 * min(1., cam * 2.6), k); some = 1. - (1. - some) * (1. - k);
    }
  }

  vec3 sol = vec3(1.36, 1.24, 1.06) * fo * luzAgua, ceu = mix(vec3(.31, .235, .175), vec3(.40, .405, .42), n.y * .5 + .5) * (.62 + .38 * fo);
  vec3 dif = ceu * mix(oc * oc, oc, .45) + sol * meia * som;
  dif += passa * sol * max(-nl, 0.) * .55 * mix(som, 1., .5) + passa * .05;
  dif += pele * vec3(.32, .07, .03) * smoothstep(.0, .28, meia) * smoothstep(.62, .22, meia) * som;
  vec3 c = cor * dif;
  c += pelo * cor * pow(1. - ndv, 3.) * .5 * oc;
  vec3 r = reflect(d, n), hv = normalize(L - d); float nh = max(dot(n, hv), 0.), a2 = rug * rug; a2 *= a2;
  float F = .045 + .955 * pow(1. - ndv, 5.), D = a2 / max(3.1416 * pow(nh * nh * (a2 - 1.) + 1., 2.), 1e-4);
  c += brilho * (min(D * .055, 2.2) * sol * lam * som + F * reflexo(r, rug) * mix(.35, 1., oc) * (1. - rug * .75));
  c += brilho * .10 * pow(1. - ndv, 3.) * max(dot(n, normalize(vec3(.75, .35, -.55))), 0.) * vec3(1., .93, .84);  // contorno de luz por trás
  c = mix(c, veu, some);
  o = vec4(paraTela(c), 1.);
}"""

_CLAROS_F = """#version 330
uniform sampler2D uTex; in vec2 uv; out vec3 o;
void main() { vec2 p = 1. / vec2(textureSize(uTex, 0)); vec3 c = vec3(0.);
  for (int j = 0; j < 2; j++) for (int i = 0; i < 2; i++) c += texture(uTex, uv + (vec2(float(i), float(j)) * 2. - 1.) * p).rgb;
  c *= .25; float l = max(c.r, max(c.g, c.b)); o = c * smoothstep(.86, 1., l); }"""

_SUAVE_F = """#version 330
uniform sampler2D uTex; uniform vec2 uDir; in vec2 uv; out vec3 o;
void main() { vec3 c = vec3(0.); float p = 0.;
  for (int i = -8; i <= 8; i++) { float k = exp(-float(i * i) * .045); c += texture(uTex, uv + uDir * float(i)).rgb * k; p += k; } o = c / p; }"""

# reduz para o tamanho final sem serrilhado, com um pouco de brilho e as bordas mais escuras
_FINAL_F = """#version 330
uniform sampler2D uTex; uniform sampler2D uClaros; uniform vec2 uSai; in vec2 uv; out vec3 o;
float w(float x) { x = abs(x); return x < 1. ? (7. * x * x * x - 12. * x * x + 16. / 3.) / 6. : x < 2. ? (-7. / 3. * x * x * x + 12. * x * x - 20. * x + 32. / 3.) / 6. : 0.; }
void main() {
  vec2 T = vec2(textureSize(uTex, 0)), e = max(T / uSai, 1.), q = vec2(uv.x, 1. - uv.y), c = q * T, i0 = floor(c - 2. * e + .5);
  vec3 s = vec3(0.); float p = 0.; int nx = int(4. * e.x + 1.), ny = int(4. * e.y + 1.);
  for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
    vec2 t = i0 + vec2(float(i), float(j)); float k = w((t.x + .5 - c.x) / e.x) * w((t.y + .5 - c.y) / e.y);
    if (k != 0.) { s += texelFetch(uTex, ivec2(clamp(t, vec2(0.), T - 1.)), 0).rgb * k; p += k; }
  }
  s /= p; s += texture(uClaros, q).rgb * .30 * (1. - s);
  float l = dot(s, vec3(.30, .59, .11)); s = mix(vec3(l), s, 1.07); s = mix(s, s * s * (3. - 2. * s), .14);
  vec2 v = uv - .5; s *= 1. - .20 * dot(v, v) * 1.6;
  s += (fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))) - .5) / 255.;
  o = s;
}"""

# uma foto com movimento de câmera, luz e vinheta (estilos que não são 3D)
_FOTO_F = """#version 330
uniform sampler2D uTex; uniform vec2 uSai; uniform vec4 uM; uniform vec2 uGira; uniform vec4 uLuz; uniform float uVin;
in vec2 uv; out vec3 o;
void main() {
  vec2 p = vec2(uv.x, 1. - uv.y) * uSai, T = vec2(textureSize(uTex, 0));
  vec2 s = vec2(uM.x * p.x + uGira.x * p.y + uM.y, uM.z * p.y + uGira.y * p.x + uM.w), c = s - .5, i = floor(c), f = c - i;
  vec2 w0 = f * (-.5 + f * (1. - .5 * f)), w1 = 1. + f * f * (-2.5 + 1.5 * f), w2 = f * (.5 + f * (2. - 1.5 * f)), w3 = f * f * (-.5 + .5 * f);
  vec2 w12 = w1 + w2, a = (i - .5) / T, b = (i + .5 + w2 / w12) / T, e = (i + 2.5) / T;
  vec3 x = texture(uTex, vec2(b.x, a.y)).rgb * w12.x * w0.y + texture(uTex, vec2(a.x, b.y)).rgb * w0.x * w12.y + texture(uTex, b).rgb * w12.x * w12.y
         + texture(uTex, vec2(e.x, b.y)).rgb * w3.x * w12.y + texture(uTex, vec2(b.x, e.y)).rgb * w12.x * w3.y;
  x /= w12.x * w0.y + w0.x * w12.y + w12.x * w12.y + w3.x * w12.y + w12.x * w3.y;
  vec2 v = vec2(uv.x, 1. - uv.y) - .5; float q = uLuz.w * (1. - uVin * pow(clamp(dot(v, v) * 2., 0., 1.), 1.1));
  o = clamp(x, 0., 1.) * uLuz.rgb * q + (fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))) - .5) / 255.;
}"""


class Placa:
    def __init__(self):
        self.ctx = moderngl.create_context(standalone=True, require=330)
        self.nome = self.ctx.info["GL_RENDERER"]
        if any(x in self.nome.lower() for x in ("gdi generic", "llvmpipe", "softpipe", "swiftshader", "basic render")):
            raise RuntimeError("sem placa de vídeo")
        c = self.ctx
        prog = lambda v, f: c.program(vertex_shader=v, fragment_shader=f)
        self.p_sombra, self.p_geo, self.p_cor = c.program(vertex_shader=_SOMBRA_V), prog(_VERTICE, _GEO_F), prog(_VERTICE, _COR_F)
        self.p_cantos, self.p_borrar, self.p_agua = prog(_TELA_V, _CANTOS_F), prog(_TELA_V, _BORRAR_F), prog(_TELA_V, _AGUA_F)
        self.p_claros, self.p_suave, self.p_final, self.p_foto = prog(_TELA_V, _CLAROS_F), prog(_TELA_V, _SUAVE_F), prog(_TELA_V, _FINAL_F), prog(_TELA_V, _FOTO_F)
        self.quad = c.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], "f4").tobytes())
        self.telas = {id(p): c.vertex_array(p, [(self.quad, "2f", "q")]) for p in (self.p_cantos, self.p_borrar, self.p_agua, self.p_claros, self.p_suave, self.p_final, self.p_foto)}
        self.t_sombra = c.depth_texture((SOMBRA, SOMBRA))
        self.t_sombra.compare_func = ""
        self.f_sombra = c.framebuffer(depth_attachment=self.t_sombra)
        self.s_ve, self.s_compara = c.sampler(filter=(moderngl.NEAREST, moderngl.NEAREST), repeat_x=False, repeat_y=False), c.sampler(filter=(moderngl.LINEAR, moderngl.LINEAR), compare_func="<=", repeat_x=False, repeat_y=False)
        self.t_rede = c.texture((512, 512), 1, dtype="f1")
        self.f_rede = c.framebuffer([self.t_rede])
        self.alvos, self.fixos, self.fotos, self.vbo, self.tam_vbo = {}, {}, {}, None, 0
        self.erros = 0

    # ---------- memória da placa ----------
    def alvo(self, w, h):
        """Telas de trabalho para um tamanho final. Ficam guardadas: criar é caro."""
        if (w, h) not in self.alvos:
            c, W, H = self.ctx, int(w * SSAA) // 2 * 2, int(h * SSAA) // 2 * 2
            g, b = (W // 2, H // 2), (W // 6, H // 6)
            a = {"W": W, "H": H, "g": g, "b": b}
            n = min(4, c.max_samples)
            a["ms"] = c.framebuffer([c.renderbuffer((W, H), 4, samples=n)], c.depth_renderbuffer((W, H), samples=n))
            a["t"] = c.texture((W, H), 4)
            a["f"] = c.framebuffer([a["t"]])
            a["t_geo"] = c.texture(g, 4, dtype="f2")
            a["t_geo"].filter, a["t_geo"].repeat_x, a["t_geo"].repeat_y = (moderngl.NEAREST, moderngl.NEAREST), False, False
            a["f_geo"] = c.framebuffer([a["t_geo"]], c.depth_renderbuffer(g))
            for k in ("c1", "c2"):
                a["t_" + k] = c.texture(g, 1)
                a["t_" + k].repeat_x = a["t_" + k].repeat_y = False
                a["f_" + k] = c.framebuffer([a["t_" + k]])
            for k in ("b1", "b2"):
                a["t_" + k] = c.texture(b, 3)
                a["t_" + k].repeat_x = a["t_" + k].repeat_y = False
                a["f_" + k] = c.framebuffer([a["t_" + k]])
            a["sai"] = c.framebuffer([c.texture((w, h), 3)])
            self.alvos[w, h] = a
        return self.alvos[w, h]

    @staticmethod
    def pontas(T, N, C, M, U):
        """Junta posição, direção, cor, material e desenho de cada ponta, do jeito que a placa lê."""
        r = np.empty((len(T), 3), FIO)
        r["p"], r["n"] = T, N
        r["c"][..., :3] = C[:, None] + .5
        r["c"][..., 3] = M[:, None]
        r["u"] = U
        return r

    def malha(self, nome, dados):
        """Partes que não mudam entre os quadros vão para a placa uma vez só."""
        if nome not in self.fixos:
            if len(self.fixos) > 40:
                for b, _ in self.fixos.values():
                    b.release()
                self.fixos.clear()
            self.fixos[nome] = (self.ctx.buffer(dados.tobytes()), dados.size)
        return self.fixos[nome]

    def _vaos(self, buf):
        c = self.ctx
        return (c.vertex_array(self.p_sombra, [(buf, "3f4 20x", "p")]), c.vertex_array(self.p_geo, [(buf, "3f4 3f4 8x", "p", "n")]),
                c.vertex_array(self.p_cor, [(buf, "3f4 3f4 4f1 2f2", "p", "n", "c", "u")]))

    def tela(self, prog, alvo):
        alvo.use()
        self.telas[id(prog)].render(moderngl.TRIANGLE_STRIP)

    # ---------- um quadro 3D ----------
    def renderizar(self, cena, cam, w, h, fundo, luz):
        c, a = self.ctx, self.alvo(w, h)
        LR, LC, alc = luz
        # peças fixas (guardadas na placa) e peças que se mexem (enviadas agora)
        partes, soltas = [], []
        for o in cena.op:
            if len(o) > 5:
                partes.append(self.malha(o[5], self.pontas(*o[:5]) if o[5] not in self.fixos else None))
            else:
                soltas.append(o)
        if soltas:
            n = sum(len(o[0]) for o in soltas)
            r, k = np.empty((n, 3), FIO), 0
            for T, N, C, M, U in soltas:
                q = r[k:k + len(T)]
                q["p"], q["n"], q["u"] = T, N, U
                q["c"][..., :3] = (C + .5)[:, None]
                q["c"][..., 3] = M[:, None]
                k += len(T)
            b = r.tobytes()
            if self.tam_vbo < len(b):
                if self.vbo:
                    self.vbo.release()
                self.tam_vbo = len(b) * 3 // 2
                self.vbo = c.buffer(reserve=self.tam_vbo, dynamic=True)
            self.vbo.orphan(self.tam_vbo)
            self.vbo.write(b)
            partes.append((self.vbo, n * 3))
        vaos = [(self._vaos(b), n) for b, n in partes]
        c.enable_only(moderngl.DEPTH_TEST)
        c.depth_func = "<"
        # 1. o que a luz enxerga
        LRb = LR.T.astype("f4").tobytes()
        for p in (self.p_sombra, self.p_cor):
            p["uLR"].write(LRb)
            p["uLC"].value, p["uAlc"].value = tuple(map(float, LC)), alc
        self.f_sombra.use()
        self.f_sombra.clear(depth=1.0)
        for (v, _, _), n in vaos:
            v.render(moderngl.TRIANGLES, n)
        # 2. forma e distância, para escurecer os cantos
        Rb, olho, F = cam.R.T.astype("f4").tobytes(), tuple(map(float, cam.olho)), (float(cam.fx), float(cam.fy))
        for p in (self.p_geo, self.p_cor):
            p["uR"].write(Rb)
            p["uOlho"].value, p["uF"].value = olho, F
        a["f_geo"].use()
        a["f_geo"].clear(0, 0, 0, 0, depth=1.0)
        for (_, v, _), n in vaos:
            v.render(moderngl.TRIANGLES, n)
        c.disable(moderngl.DEPTH_TEST)
        a["t_geo"].use(0)
        self.p_cantos["uGeo"].value, self.p_cantos["uF"].value = 0, F
        self.tela(self.p_cantos, a["f_c1"])
        for de, para, d in (("c1", "c2", (1.4 / a["g"][0], 0)), ("c2", "c1", (0, 1.4 / a["g"][1]))):
            a["t_" + de].use(1)
            self.p_borrar["uTex"].value, self.p_borrar["uGeo"].value, self.p_borrar["uDir"].value = 1, 0, d
            self.tela(self.p_borrar, a["f_" + para])
        # 3. a cor
        p = self.p_cor
        if cena.agua:
            self.p_agua["uT"].value = cena.t
            self.tela(self.p_agua, self.f_rede)
        self.t_sombra.use(2), self.s_ve.use(2)
        self.t_sombra.use(3), self.s_compara.use(3)
        a["t_c1"].use(4), self.t_rede.use(5)
        p["uSombra"].value, p["uSombraC"].value, p["uCantos"].value, p["uRede"].value = 2, 3, 4, 5
        p["uTam"].value, p["uT"].value, p["uTransp"].value, p["uNA"].value = (a["W"], a["H"]), cena.t, 0, len(cena.agua[:3])
        if cena.agua:
            g = (cena.agua + [((0, 0, 0), (1, 1, 1), (0, 0, 0), 0)] * 3)[:3]
            p["uAc"].write(np.array([x[0] for x in g], "f4").tobytes())
            p["uAm"].write(np.array([x[1] for x in g], "f4").tobytes())
            p["uAcor"].write(np.array([[*(v / 255 for v in x[2]), x[3]] for x in g], "f4").tobytes())
        a["ms"].use()
        c.enable_only(moderngl.DEPTH_TEST)
        a["ms"].clear(*(v / 255 for v in fundo), 1.0, depth=1.0)
        for (_, _, v), n in vaos:
            v.render(moderngl.TRIANGLES, n)
        tr = [x for x in cena.tr if len(x) < 7]  # a caixa de água é só para o desenho por software
        solta = None
        if tr:
            T, N, C, A, V = (np.concatenate([x[i] for x in tr]) for i in range(5))
            z = (T.mean(1) - cam.olho) @ cam.R[2]
            i = np.argsort(z, kind="stable")
            r = np.empty((len(i), 3), FIO)
            r["p"], r["n"] = T[i], N[i]
            r["c"][..., :3] = C[i][:, None] + .5
            r["c"][..., 3] = (A[i] * 255 + .5)[:, None]
            r["u"][..., 0], r["u"][..., 1] = V[i][:, None], 0
            solta = c.buffer(r.tobytes())
            v = c.vertex_array(p, [(solta, "3f4 3f4 4f1 2f2", "p", "n", "c", "u")])
            p["uTransp"].value = 1
            c.enable(moderngl.BLEND)
            c.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA
            a["ms"].depth_mask = False
            v.render(moderngl.TRIANGLES)
            a["ms"].depth_mask = True
            v.release()
        c.copy_framebuffer(a["f"], a["ms"])
        c.enable_only(moderngl.NOTHING)
        # 4. acabamento e volta para o programa
        self.s_ve.clear(2), self.s_compara.clear(3)
        a["t"].use(0)
        self.p_claros["uTex"].value = 0
        self.tela(self.p_claros, a["f_b1"])
        for de, para, d in (("b1", "b2", (1.2 / a["b"][0], 0)), ("b2", "b1", (0, 1.2 / a["b"][1]))):
            a["t_" + de].use(1)
            self.p_suave["uTex"].value, self.p_suave["uDir"].value = 1, d
            self.tela(self.p_suave, a["f_" + para])
        a["t_b1"].use(1)
        self.p_final["uTex"].value, self.p_final["uClaros"].value, self.p_final["uSai"].value = 0, 1, (w, h)
        self.tela(self.p_final, a["sai"])
        im = Image.frombytes("RGB", (w, h), a["sai"].read(components=3, alignment=1))
        for vs, _ in vaos:
            for v in vs:
                v.release()
        if solta:
            solta.release()
        return im

    # ---------- uma foto com câmera e luz ----------
    def foto(self, chave, im, w, h, m, gira=(0, 0), luz=1.0, vinheta=0.0, tinta=(1, 1, 1)):
        """A foto vai para a placa uma vez só; com a chave "viva", vai a cada quadro. m = (zoom x, início x, zoom y, início y)."""
        c = self.ctx
        if chave == "viva" and chave in self.fotos and self.fotos[chave].size != im.size:
            self.fotos.pop(chave).release()
        if chave not in self.fotos:
            if len(self.fotos) >= 10:
                self.fotos.pop(next(iter(self.fotos))).release()
            t = c.texture(im.size, 3, im.tobytes(), alignment=1)
            t.repeat_x = t.repeat_y = False
            self.fotos[chave] = t
        elif chave == "viva":
            self.fotos[chave].write(im.tobytes(), alignment=1)
        k = ("foto", w, h)
        if k not in self.alvos:
            self.alvos[k] = c.framebuffer([c.texture((w, h), 3)])
        c.enable_only(moderngl.NOTHING)
        self.fotos[chave].use(0)
        p = self.p_foto
        p["uTex"].value, p["uSai"].value, p["uM"].value, p["uGira"].value = 0, (w, h), tuple(map(float, m)), tuple(map(float, gira))
        p["uLuz"].value, p["uVin"].value = (*map(float, tinta), float(luz)), float(vinheta)
        self.tela(p, self.alvos[k])
        return Image.frombytes("RGB", (w, h), self.alvos[k].read(components=3, alignment=1))


_placa, _tentou = None, False


def abrir():
    """A placa pronta para desenhar, ou None quando este computador não tem uma que sirva."""
    global _placa, _tentou
    if not _tentou:
        _tentou = True
        if moderngl and not os.environ.get("VULTO_SEM_PLACA"):
            try:
                _placa = Placa()
            except Exception:
                _placa = None
    return _placa


def desistir():
    """A placa falhou no meio do caminho: daqui para a frente, o processador desenha."""
    global _placa
    _placa = None
