// node --experimental-strip-types ne lit pas le JSX : lancé par « npm test » avec esbuild (fourni par Remotion).
import {decouper} from "./lib";
const m = (s: string) => s.split(" ").map((x) => ({mot: x.replace("*", ""), cle: x.startsWith("*"), debut: 0, fin: 0}));
const l = (s: string) => decouper(m(s), 24).map((b) => b.map((x) => x.mot).join(" ")).join(" | ");
const attendu: [string, string][] = [
  ["Tu joues ? Il passe".replace(" ?", "\u00a0?"), "Tu joues\u00a0? | Il passe"],
  ["et Apple ne le met plus à jour.", "et Apple | ne le met plus à jour."],
  ["et il devient ton *tableau *de *bord.", "et il devient | ton tableau de bord."],
];
for (const [s, r] of attendu) if (l(s) !== r) throw new Error(`${l(s)}  ≠  ${r}`);
console.log("ok");
