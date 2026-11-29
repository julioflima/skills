// Paleta e tempos da marca. Fonte: identidade/design-guide.md do cliente.
export const NAVY = '#0A3D6B';
export const LIMA = '#B7E03A';
export const PAPEL = '#F4F9FD';
export const VERMELHO = '#FF2D2D';

export const FPS = 30;
export const W = 1080;
export const H = 1920;
export const DUR_S = 53.9;

export const s = (sec: number) => Math.round(sec * FPS);

// espelha o corte que esta no CapCut
export const CENA = {
  logoIn: 0.6,
  mud: [4.3, 8.6] as const,      // banheiro sujo, com panoramica
  clean: [8.6, 11.1] as const,   // o depois
  reveal: [29.9, 36.4] as const, // a revelacao
  tresHoras: [19.6, 23.4] as const,
  prazo: [42.0, 46.8] as const,
  desconto: [46.8, 50.1] as const,
};

// panoramica de s01b, identica a que prep.py renderizou
export const MUD_PAN = {imgW: 2560, imgH: 1920, win: 1080, from: 0.14, to: 0.86};
// encardido, em fracao da foto
export const SUJEIRA = [
  {x: 0.405, y: 0.385, r: 0.058},
  {x: 0.830, y: 0.283, r: 0.072},
  {x: 0.545, y: 0.862, r: 0.062},
];
