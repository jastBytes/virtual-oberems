// Names that the type checker cannot find in game/*.js, for tests/names.py. Not part of the game.
declare const THREE: any; // three-r188.js
// set in game/index.html
declare const LITE: boolean, TEXI: any, REALM: any;
declare const BUILD: string, RELEASE: string, VERSION: string, VER: Record<string, string>;
declare function ver(file: string): string;
declare function issue(template: string, fields: Record<string, string>): void;
declare const DIAG: any; // diag.js, only with ?diagnose
declare const webkitAudioContext: typeof AudioContext; // old Safari
declare const EN: Record<string, string>, EN_CREDITS: string; // en.js, only in English
declare let LANG: string;
declare function tr(text: string, ...values: any[]): string;
