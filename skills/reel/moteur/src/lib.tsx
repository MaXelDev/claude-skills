// Briques communes à tous les reels. Tout dépend de useT() (secondes) : jamais d'horloge ni de CSS transition.
import "@fontsource-variable/figtree";
import "@fontsource/jetbrains-mono/500.css";
import "@fontsource/jetbrains-mono/700.css";
import React from "react";
import {AbsoluteFill, Audio, Easing, Img, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig} from "remotion";

export const C = {fond: "#07090d", carte: "#141922", trait: "#262d3a", texte: "#f4f7fb", gris: "#6d7788", accent: "#35d6c0", violet: "#a78bfa", rose: "#ff8ab5", ambre: "#ffc857", rouge: "#ff5a5f"};
export const TITRE = "'Figtree Variable', sans-serif";
export const CODE = "'JetBrains Mono', monospace";

/** Au rendu final, le flou de mouvement est réel (images moyennées) : ne pas en simuler un second. */
export const FLOU_REEL = Number(process.env.REMOTION_IPS ?? 30) > 60;

export type Mot = {mot: string; cle: boolean; debut: number; fin: number};
export type Voix = {duree: number; phrases: {id: string; debut: number; fin: number; mots: Mot[]}[]};

// Arriver = freiner ; partir = accélérer ; traverser = lent, rapide, lent.
export const pose = Easing.bezier(0.16, 1, 0.3, 1);
export const part = Easing.bezier(0.6, 0, 0.9, 0.3);
export const file = Easing.bezier(0.7, 0, 0.18, 1);
export const rebond = Easing.bezier(0.34, 1.45, 0.64, 1);

export const useT = () => useCurrentFrame() / useVideoConfig().fps;
/** Passe de a à b entre t0 et t0 + d. */
export const va = (t: number, t0: number, d: number, a = 0, b = 1, ease = pose) =>
  interpolate(t, [t0, t0 + d], [a, b], {easing: ease, extrapolateLeft: "clamp", extrapolateRight: "clamp"});
/** Suite de poses : chaque étape [instant, durée, valeurs] part de là où on en est. */
export type Etape<K extends string> = [number, number, Partial<Record<K, number>>, ((x: number) => number)?];
export function suivre<K extends string>(t: number, depart: Record<K, number>, etapes: Etape<K>[]) {
  const v = {...depart};
  for (const [t0, d, cible, ease = file] of etapes) {
    if (t <= t0) break;
    const p = va(t, t0, d, 0, 1, ease);
    for (const k in cible) v[k] = v[k] + (cible[k]! - v[k]) * p;
  }
  return v;
}

/** Instants de la voix : quand("cartes", "musique") = début de ce mot dans cette phrase. */
export const reperes = (voix: Voix) => ({
  quand: (id: string, mot?: string) => {
    const p = voix.phrases.find((x) => x.id === id);
    if (!p) throw new Error(`Phrase inconnue : ${id}`);
    if (!mot) return p.debut;
    const m = p.mots.find((x) => x.mot.toLowerCase().startsWith(mot.toLowerCase()));
    if (!m) throw new Error(`« ${mot} » absent de la phrase ${id}`);
    return m.debut;
  },
  fin: (id: string) => voix.phrases.find((x) => x.id === id)!.fin,
});

/** Découpe une phrase en lignes équilibrées : coupe d'abord à la ponctuation, jamais dans un groupe clé. */
export function decouper(mots: Mot[], max: number): Mot[][] {
  const long = (m: Mot[]) => m.map((x) => x.mot).join(" ").length;
  if (long(mots) <= max && !mots.slice(0, -1).some((m) => /[.?!…]$/.test(m.mot))) return [mots];
  let coupe = 0, mieux = Infinity;
  for (let i = 1; i < mots.length; i++) {
    const avant = mots[i - 1].mot;
    if (mots[i - 1].cle && mots[i].cle && !/[,;:]$/.test(avant)) continue;
    const liaison = avant.length <= 3 && !/[^\p{L}']$/u.test(avant); // ne pas finir une ligne sur « à », « de », « ton »
    const cout = Math.abs(long(mots.slice(0, i)) - long(mots.slice(i))) + (/[.?!…]$/.test(avant) ? -99 : /[,;:]$/.test(avant) ? -9 : 0) + (liaison ? 12 : 0);
    if (cout < mieux) (mieux = cout), (coupe = i);
  }
  return coupe ? [...decouper(mots.slice(0, coupe), max), ...decouper(mots.slice(coupe), max)] : [mots];
}

/** Sous-titres : le mot dit est blanc, les mots passés sont gris, le mot clé est posé sur la couleur d'accent. */
export const SousTitres: React.FC<{voix: Voix; y?: number; taille?: number; max?: number; accent?: string}> = ({voix, y = 300, taille = 82, max = 24, accent = C.accent}) => {
  const t = useT();
  const blocs = voix.phrases.flatMap((p) => decouper(p.mots, max));
  const avance = 0.05; // le texte précède la voix d'un souffle
  const n = blocs.findLastIndex((b) => b[0].debut - avance <= t);
  if (n < 0) return null;
  const bloc = blocs[n];
  return (
    <>
    <div style={{position: "absolute", inset: "0 0 auto", height: y + 330, background: `linear-gradient(${C.fond} ${y + 90}px, transparent)`}} />
    <div style={{position: "absolute", top: y, left: 70, right: 70, textAlign: "center", fontFamily: TITRE, fontSize: taille, lineHeight: 1.22, letterSpacing: "-0.03em", textWrap: "balance"} as React.CSSProperties}>
      {bloc.map((m, i) => {
        const d = m.debut - avance, p = va(t, d, 0.22), dit = t >= d, actif = dit && (i === bloc.length - 1 || t < bloc[i + 1].debut - avance);
        const colleG = m.cle && bloc[i - 1]?.cle, colleD = m.cle && bloc[i + 1]?.cle;
        return (
          <React.Fragment key={i}>
            <span style={{display: "inline-block", opacity: dit ? Math.min(1, p * 2) : 0, transform: `translateY(${(1 - p) * 26}px)`, filter: p < 1 ? `blur(${(1 - p) * 9}px)` : "none", fontWeight: actif || m.cle ? 800 : 500,
              color: m.cle ? C.fond : actif ? C.texte : "#8d97a8", background: m.cle ? accent : "none", padding: m.cle ? `0 ${colleD ? 12 : 20}px 4px ${colleG ? 12 : 20}px` : 0,
              borderRadius: `${colleG ? 0 : 18}px ${colleD ? 0 : 18}px ${colleD ? 0 : 18}px ${colleG ? 0 : 18}px`}}>{m.mot}</span>
            {colleD ? "" : " "}
          </React.Fragment>
        );
      })}
    </div>
    </>
  );
};

/** Fond vivant : deux halos lents et un grain fin. */
export const Fond: React.FC<{teinte?: string; force?: number}> = ({teinte = C.accent, force = 1}) => {
  const t = useT();
  return (
    <AbsoluteFill style={{background: C.fond}}>
      <AbsoluteFill style={{opacity: 0.34 * force, background: `radial-gradient(620px 620px at ${540 + 190 * Math.sin(t * 0.5)}px ${1050 + 120 * Math.cos(t * 0.4)}px, ${teinte}, transparent)`}} />
      <AbsoluteFill style={{opacity: 0.22, background: `radial-gradient(700px 520px at ${240 + 120 * Math.cos(t * 0.35)}px ${1750 + 60 * Math.sin(t * 0.6)}px, ${C.violet}, transparent)`}} />
      <AbsoluteFill style={{opacity: 0.35, backgroundImage: `radial-gradient(${C.trait} 1.6px, transparent 1.7px)`, backgroundSize: "46px 46px", backgroundPosition: `0 ${-t * 9}px`, maskImage: "radial-gradient(800px 900px at 50% 58%, #000, transparent)"}} />
      <AbsoluteFill style={{opacity: 0.045, backgroundImage: `url(${staticFile("grain.png")})`, mixBlendMode: "overlay"}} />
      <AbsoluteFill style={{opacity: 0.022, backgroundImage: `url(${staticFile("grain.png")})`}} />
    </AbsoluteFill>
  );
};

/** Étiquette courte qui se pose ; barre = instant où elle est rayée. */
export const Puce: React.FC<{t0: number; t1?: number; barre?: number; couleur?: string; taille?: number; children: React.ReactNode}> = ({t0, t1 = 1e9, barre, couleur = C.accent, taille = 44, children}) => {
  const t = useT(), p = va(t, t0, 0.3, 0, 1, rebond), s = va(t, t1, 0.2, 0, 1, part), b = barre === undefined ? 0 : va(t, barre, 0.22);
  if (t < t0 || s >= 1) return null;
  return (
    <span style={{position: "relative", display: "inline-block", whiteSpace: "nowrap", fontFamily: TITRE, fontWeight: 700, fontSize: taille, color: b ? C.gris : C.texte, background: C.carte, border: `3px solid ${b ? C.trait : couleur}`, borderRadius: 999, padding: "12px 32px 14px", transform: `scale(${0.6 + 0.4 * p}) translateY(${s * 60}px)`, opacity: Math.min(1, p * 3) * (1 - s)}}>
      {children}
      {barre !== undefined && <i style={{position: "absolute", left: 18, top: "50%", height: 7, borderRadius: 9, width: `calc(${b * 100}% - ${36 * b}px)`, background: C.rouge}} />}
    </span>
  );
};

/** Touche de clavier ; appui = instants où elle s'enfonce. */
export const Touche: React.FC<{appui: number[]; couleur?: string; large?: number; children: React.ReactNode}> = ({appui, couleur = C.accent, large = 170, children}) => {
  const t = useT(), e = Math.max(0, ...appui.map((a) => va(t, a - 0.06, 0.07) - va(t, a + 0.12, 0.25)));
  return (
    <span style={{display: "inline-grid", placeItems: "center", minWidth: large, height: 150, padding: "0 34px", boxSizing: "border-box", borderRadius: 30, fontFamily: TITRE, fontWeight: 700, fontSize: 62, color: e > 0.4 ? C.fond : C.texte,
      background: e > 0.4 ? couleur : "linear-gradient(#262d3a, #171c25)", border: `3px solid ${e > 0.4 ? couleur : "#3a4354"}`, transform: `translateY(${16 * e}px)`, boxShadow: `0 ${18 - 14 * e}px 0 ${e > 0.4 ? "#0008" : "#0b0e14"}, 0 ${34 - 20 * e}px 50px #000a, 0 0 ${90 * e}px ${couleur}66`}}>{children}</span>
  );
};

/** Pointeur de souris ; clic = instants d'appui. */
export const Souris: React.FC<{x: number; y: number; clic?: number[]; taille?: number}> = ({x, y, clic = [], taille = 70}) => {
  const t = useT(), e = Math.max(0, ...clic.map((a) => va(t, a - 0.05, 0.06) - va(t, a + 0.06, 0.18)));
  return <svg viewBox="0 0 24 24" style={{position: "absolute", left: x, top: y, width: taille, zIndex: 30, transform: `scale(${1 - 0.18 * e})`, transformOrigin: "20% 10%", filter: "drop-shadow(0 6px 10px #000a)"}}><path d="M4 2l15 11-6.5 1L9 21z" fill="#fff" stroke="#111" strokeWidth="1.4" strokeLinejoin="round" /></svg>;
};

/** Liste courte dont les lignes arrivent puis se cochent. La première, encadrée d'ambre, est la vraie contrainte. */
export const Etapes: React.FC<{lignes: string[]; t0: number; coche: number; t1: number; y?: number}> = ({lignes, t0, coche, t1, y = 1235}) => {
  const t = useT(), s = va(t, t1, 0.25, 0, 1, part);
  if (t < t0 || s >= 1) return null;
  return (
    <div style={{position: "absolute", left: 150, top: y, width: 740, opacity: 1 - s, transform: `translateY(${s * 120}px)`}}>
      {lignes.map((n, i) => {
        const p = va(t, t0 + i * 0.13, 0.4), ok = va(t, coche + i * 0.13, 0.25, 0, 1, rebond);
        return (
          <div key={n} style={{display: "flex", alignItems: "center", gap: 28, marginBottom: 20, padding: "22px 30px", borderRadius: 26, background: C.carte, border: `3px solid ${i ? C.trait : C.ambre}`, fontFamily: TITRE, fontWeight: 700, fontSize: 46, color: C.texte, opacity: Math.min(1, p * 2), transform: `translateX(${(1 - p) * 180}px)`}}>
            <span style={{position: "relative", width: 58, height: 58, flex: "none", borderRadius: 99, border: `4px solid ${C.gris}`, boxSizing: "border-box", display: "grid", placeItems: "center", fontSize: 30, fontFamily: CODE}}>{i + 1}
              <svg viewBox="0 0 24 24" style={{position: "absolute", inset: -5, transform: `scale(${ok})`}}><circle cx="12" cy="12" r="12" fill={C.accent} /><path d="M6.5 12.5l3.6 3.6 7.4-8" fill="none" stroke={C.fond} strokeWidth="2.8" strokeLinecap="round" strokeLinejoin="round" /></svg>
            </span>{n}
          </div>
        );
      })}
    </div>
  );
};

/** Fin : le profil arrive, le bouton Suivre s'allume, puis le lien de la bio est touché. Aucun système cité : ça ferait fuir. */
export const Bio: React.FC<{nom: string; icone: React.ReactNode; t0: number; clic: number; t1: number; accent?: string; note?: string; y?: number}> = ({nom, icone, t0, clic, t1, accent = C.accent, note = "Gratuit, open source", y = 610}) => {
  const t = useT(), p = va(t, t0, 0.45), s = va(t, t1, 0.35, 0, 1, part), r = va(t, clic, 0.35, 0, 1, rebond), suit = va(t, (t0 + clic) / 2, 0.35, 0, 1, rebond), bat = 1 + 0.025 * r * Math.sin((t - clic) * 9);
  if (t < t0) return null;
  return (
    <div style={{position: "absolute", left: 120, top: y, width: 840, zIndex: 20, boxSizing: "border-box", padding: "38px 40px 40px", borderRadius: 46, background: C.carte, border: `3px solid ${C.trait}`, fontFamily: TITRE, color: C.texte, boxShadow: "0 50px 110px #000c", opacity: Math.min(1, p * 2) * (1 - s), transform: `translateY(${(1 - p) * 160 - s * 80}px) scale(${0.9 + 0.1 * p})`}}>
      <div style={{display: "flex", alignItems: "center", gap: 30}}>
        <div style={{width: 128, height: 128, flex: "none", borderRadius: 32, overflow: "hidden"}}>{icone}</div>
        <div style={{flex: 1, fontSize: 54, fontWeight: 800, lineHeight: 1.1, letterSpacing: "-0.02em"}}>{nom}<div style={{marginTop: 8, fontSize: 34, fontWeight: 500, letterSpacing: 0, color: "#a3adbd"}}>{note}</div></div>
        <span style={{padding: "18px 34px", borderRadius: 22, fontSize: 38, fontWeight: 700, background: suit > 0.5 ? C.rouge : "#2a313e", transform: `scale(${0.92 + 0.08 * suit})`}}>Suivre</span>
      </div>
      <div style={{marginTop: 32, display: "flex", alignItems: "center", gap: 22, height: 108, padding: "0 32px", borderRadius: 28, fontSize: 46, fontWeight: 700, color: r > 0.5 ? C.fond : C.texte, background: r > 0.5 ? accent : "#222936", transform: `scale(${bat})`, boxShadow: `0 0 ${70 * r}px ${accent}55`}}>
        <svg width="50" viewBox="0 0 24 24"><path d="M10 14a4.5 4.5 0 0 0 6.4 0l3-3A4.5 4.5 0 0 0 13 4.6l-1.2 1.2M14 10a4.5 4.5 0 0 0-6.4 0l-3 3A4.5 4.5 0 0 0 11 19.4l1.2-1.2" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" /></svg>
        Le lien est dans ma bio
      </div>
      <Souris x={640 + 260 * (1 - va(t, clic - 0.5, 0.5, 0, 1, file))} y={255 + 200 * (1 - va(t, clic - 0.5, 0.5, 0, 1, file))} clic={[clic]} taille={84} />
    </div>
  );
};
export const Icone: React.FC<{src: string}> = ({src}) => <Img src={staticFile(src)} style={{width: "100%", height: "100%", display: "block"}} />;

/** Bruitage posé à l'instant t. */
export const Bruit: React.FC<{t: number; son: "souffle" | "pop" | "clic" | "impact" | "eveil"; v?: number}> = ({t, son, v = 0.35}) => {
  const {fps} = useVideoConfig();
  return <Sequence from={Math.max(0, Math.round(t * fps))} layout="none"><Audio src={staticFile(`sons/${son}.wav`)} volume={v} /></Sequence>;
};
export const Bande: React.FC<{nom: string; duree: number; fond?: number}> = ({nom, duree, fond = 0.13}) => {
  const {fps} = useVideoConfig();
  return (
    <>
      <Audio src={staticFile(`${nom}/voix.wav`)} />
      <Audio loop src={staticFile("sons/fond.wav")} volume={(f) => fond * interpolate(f / fps, [0, 0.3, duree - 0.7, duree], [0.3, 1, 1, 0.2], {extrapolateRight: "clamp"})} />
    </>
  );
};
