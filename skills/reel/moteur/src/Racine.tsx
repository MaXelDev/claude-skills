import React from "react";
import {Composition} from "remotion";
import type {Voix} from "./lib";
import {Exemple} from "./reels/exemple/Video";
import exemple from "./reels/exemple/voix.json";

const IPS = Number(process.env.REMOTION_IPS ?? 30);
// Un reel = une ligne : identifiant, composant, voix.
const REELS: [string, React.FC, Voix][] = [["exemple", Exemple, exemple]];

export const Racine: React.FC = () => (
  <>{REELS.map(([id, Video, voix]) => <Composition key={id} id={id} component={Video} durationInFrames={Math.ceil(voix.duree * IPS)} fps={IPS} width={1080} height={1920} />)}</>
);
