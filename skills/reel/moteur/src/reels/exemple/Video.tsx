// Le plus petit reel complet : un objet persistant, piloté par les mots de la voix.
import React from "react";
import {AbsoluteFill} from "remotion";
import {Bande, Bruit, C, Fond, Puce, SousTitres, file, part, pose, reperes, suivre, useT} from "../../lib";
import voix from "./voix.json";

const {quand} = reperes(voix);
const T = {idee: quand("accroche", "idée"), objet: quand("suite", "objet"), plan: quand("suite", "plan")};

export const Exemple: React.FC = () => {
  const t = useT();
  const o = suivre(t, {x: 540, y: 1300, l: 160, h: 160, r: 80}, [
    [0, 0.6, {y: 1000}, pose],
    [T.idee - 0.1, 0.5, {l: 320, h: 320, r: 90}, file],
    [T.objet - 0.1, 0.55, {l: 760, h: 520, r: 48}, file],
    [voix.duree - 0.35, 0.35, {y: 2300}, part],
  ]);
  return (
    <AbsoluteFill>
      <Fond />
      <div style={{position: "absolute", left: o.x - o.l / 2, top: o.y - o.h / 2 + Math.sin(t * 1.7) * 8, width: o.l, height: o.h, borderRadius: o.r, background: `linear-gradient(135deg, ${C.accent}, ${C.violet})`}} />
      <div style={{position: "absolute", top: 1380, width: 1080, textAlign: "center"}}><Puce t0={T.plan} t1={voix.duree - 0.3}>Plan suivant</Puce></div>
      <SousTitres voix={voix} />
      <Bande nom="exemple" duree={voix.duree} />
      <Bruit t={T.idee} son="pop" /><Bruit t={T.objet - 0.1} son="souffle" />
    </AbsoluteFill>
  );
};
