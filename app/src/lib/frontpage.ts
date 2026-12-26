/** The front page: curated "Hvad sker der, hvis …" questions, each answered by a solved
 *  unfinanced scenario exactly as solved — no scaling, no mirroring. Spec:
 *  docs/superpowers/specs/2026-09-25-front-page-design.md (makroskop-169). */
import { cardTiles, formatPersons, tilePhrases, type CardLevels, type CardTile } from './card';
import { MIN_PERSONS } from './answer';
import type { Scenario, ScenarioDefinition } from './data';
import { RECOMPUTING } from './notices';

export interface Question {
	/** Short form on the chip. */
	chip: string;
	/** The question after "Hvad sker der, hvis …". */
	question: string;
	/** Scenario file stem in static/data/shocks. */
	file: string;
	/** The scenario's definition.changeDa the wording was written against; a test pins it,
	 *  so a catalog change of size fails instead of shipping a wrong question. */
	solvedAs: string;
	/** The move (factor, delta) the wording was written for. Tests pin it against both the catalog
	 *  (definition) and the solver's own stamp (scenario.solved, makroskop-gnp.1); where the
	 *  scenario carries the instrument's series (Rente), also against the solved series itself. */
	solvedMove: { factor: number; delta: number };
}

/** Demand shocks fade within five years as wages adjust; the labour-supply shock keeps
 *  growing — the set is chosen so that contrast shows without prose. Default first. */
const ALL_QUESTIONS: Question[] = [
	{ chip: 'renten stiger', question: 'ECB hæver renten med 1 pct.-point?', file: 'Rente_ufin', solvedAs: '+1 pct.-point (100 basispoint)', solvedMove: { factor: 1, delta: 0.01 } },
	{ chip: 'momsen sænkes', question: 'momsen sænkes fra 25 til 24,5 pct.?', file: 'Moms_ned_ufin', solvedAs: '−2 pct. af satsen', solvedMove: { factor: 0.98, delta: 0 } },
	{ chip: 'bundskatten hæves', question: 'bundskatten hæves med 1 pct.-point?', file: 'Bundskat_ufin', solvedAs: '+1 pct.-point', solvedMove: { factor: 1, delta: 0.01 } },
	{ chip: 'det offentlige forbrug øges', question: 'det offentlige forbrug øges med 1 pct.?', file: 'Offentligt_forbrug_ufin', solvedAs: '+1 pct.', solvedMove: { factor: 1.01, delta: 0 } },
	{ chip: 'eksporten vokser', question: 'eksportmarkederne bliver 1 pct. større?', file: 'Eksportmarkedsvaekst_ufin', solvedAs: '+1 pct.', solvedMove: { factor: 1.01, delta: 0 } },
	{ chip: 'flere vil arbejde', question: '1 pct. flere vil arbejde?', file: 'Arbejdsudbud_beskaeftigelse_ufin', solvedAs: '+1 pct.', solvedMove: { factor: 1.01, delta: 0 } }
];

/** The questions on the page: a scenario under recomputation (lib/notices.ts) is left out
 *  until its re-solve is ingested. */
export const QUESTIONS: Question[] = ALL_QUESTIONS.filter((q) => !RECOMPUTING[q.file.replace(/_ufin$/, '')]);

const COUNT_WORDS = ['Nul', 'Ét', 'To', 'Tre', 'Fire', 'Fem', 'Seks', 'Syv', 'Otte', 'Ni', 'Ti'];

/** "Fem", "Seks", … for the description; digits beyond ten. */
export function countWord(n: number): string {
	return COUNT_WORDS[n] ?? String(n);
}

const ANSWER_SERIES = ['qBNP', 'nL', 'saldo2bnp'] as const;

export interface TrimmedScenario {
	shock: string;
	variation: string;
	definition: Pick<ScenarioDefinition, 'firstYear' | 'changeDa'>;
	deviations: Record<string, (number | null)[]>;
}

/** Only what the answer uses: ~3 KB instead of the 54 KB scenario file, per question in the page. */
export function trimScenario(scenario: Scenario): TrimmedScenario {
	const def = scenario.definition;
	if (!def) throw new Error(`${scenario.shock}${scenario.variation}: scenario has no definition`);
	return {
		shock: scenario.shock,
		variation: scenario.variation,
		definition: { firstYear: def.firstYear, changeDa: def.changeDa },
		deviations: Object.fromEntries(ANSWER_SERIES.map((key) => [key, scenario.deviations[key] ?? []]))
	};
}

/** Employment five years on (shock year + 4), in persons, against year 1. Effects under
 *  MIN_PERSONS count as none, as in the scenario page's answer sentence. */
export function fiveYearLine(y1: number, y5: number): string {
	const persons = `${formatPersons(y5)} personer`;
	if (Math.abs(y1) < MIN_PERSONS && Math.abs(y5) < MIN_PERSONS) return 'Beskæftigelsen påvirkes stort set ikke, heller ikke efter 5 år.';
	if (Math.abs(y5) < MIN_PERSONS || Math.abs(y5) <= 0.2 * Math.abs(y1)) return `Efter 5 år er beskæftigelseseffekten næsten væk (${persons}).`;
	if (Math.sign(y5) === Math.sign(y1) && Math.abs(y5) > Math.abs(y1)) {
		// the year-1 tile shows the rounded number: "vokset til" the same number would read oddly
		return formatPersons(y5) === formatPersons(y1) ? `Efter 5 år er effekten stadig ${persons}.` : `Efter 5 år er effekten vokset til ${persons}.`;
	}
	if (Math.sign(y5) === -Math.sign(y1)) return `Efter 5 år er effekten vendt: ${persons}.`;
	return `Efter 5 år: ${persons} i beskæftigelse i forhold til grundforløbet.`;
}

export interface Answer {
	question: Question;
	tiles: CardTile[];
	/** What kind of shock this is — the questions read like one-off events, the runs are not. */
	framing: string;
	/** null when a deviation or a baseline level is missing */
	fiveYear: string | null;
	chart: { key: string; label: string; values: (number | null)[] }[];
	/** The scenario's own page (share card, full explorer). */
	href: string;
}

export function buildAnswer(input: {
	question: Question;
	scenario: TrimmedScenario;
	yearStart: number;
	/** baseline levels in the shock year */
	levels: CardLevels | null;
	/** baseline employment (thousand persons) in the shock year + 4 */
	nL5: number | null;
}): Answer {
	const { question, scenario, yearStart, levels, nL5 } = input;
	const y1 = scenario.definition.firstYear;
	const nL = scenario.deviations.nL;
	const d1 = nL?.[y1 - yearStart];
	const d5 = nL?.[y1 + 4 - yearStart];
	const fiveYear =
		d1 == null || d5 == null || levels == null || nL5 == null
			? null
			: fiveYearLine((d1 / 100) * levels.nL * 1000, (d5 / 100) * nL5 * 1000);
	return {
		question,
		tiles: cardTiles({ scenario, definition: scenario.definition, yearStart, levels, scale: 1 }),
		framing: `Varigt, ${scenario.variation === '_ufin' ? 'ufinansieret' : 'finansieret'} stød fra ${y1} · tallene er afvigelser fra grundforløbet`,
		fiveYear,
		chart: [
			{ key: 'qBNP', label: 'BNP', values: scenario.deviations.qBNP ?? [] },
			{ key: 'nL', label: 'Beskæftigelse', values: nL ?? [] }
		],
		href: `/scenarier/${question.file}/`
	};
}

export interface PageHead {
	title: string;
	description: string;
	/** The page's own share picture in /og/, instead of the site's. */
	image?: { file: string; alt: string };
}

/** The front page's <title> and description; the description carries the default answer. */
export function homeHead(answer: Answer): PageHead {
	const said = tilePhrases(answer.tiles);
	const numbers = [said.nL, said.qBNP, said.saldo2bnp].filter(Boolean);
	return {
		title: 'MAKROskop – spørg Finansministeriets model, hvad der sker, hvis …',
		description:
			`Hvad sker der, hvis ${answer.question.question}` +
			(numbers.length ? ` MAKRO, varigt og ufinansieret: ${numbers.join(', ')}.` : '') +
			` ${countWord(QUESTIONS.length)} spørgsmål til Finansministeriets model, besvaret med MAKROskops frie løser.`
	};
}
