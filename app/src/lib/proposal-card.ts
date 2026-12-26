/** The share picture of one proposal preset (makroskop-gnp.11): the same frame as a scenario card, with
 *  what the page shows of the package. The same figures for every proposal: GDP and the public balance,
 *  both in the two later years of the page's table, so the gain and the cost carry equal weight.
 *  Employment is left out: it is mostly the ministry's own estimate, which the package takes as input.
 *  Pure and alias-free, like card.ts, so scripts/og-images.ts draws exactly what the page names. */
import type { CardPicture } from './card-svg';
import type { Sizing } from './data';
import { signedDa } from './format';
import { superpose } from './package';
import { proposalDateDa, proposalPackage, statusDa, type Proposal } from './proposal';

export interface ProposalCard extends CardPicture {
	image: string;
	imageAlt: string;
}

export interface ProposalCardInput {
	/** Deviations by series of a shock's published scenario at ×1. */
	deviations: (shock: string) => Record<string, (number | null)[]>;
	yearStart: number;
	/** The first year the proposal applies. */
	firstYear: number;
	modelName: string;
}

const LONG_RUN = 2050;
const SPARKLINE_YEARS = 16;
/** At most two decimals, as the page's table shows them. */
const daShown = new Intl.NumberFormat('da-DK', { maximumFractionDigits: 2 });

export function proposalCard(p: Proposal, sizing: Sizing, input: ProposalCardInput): ProposalCard {
	const { components } = proposalPackage(p, sizing);
	const total = (key: string) =>
		superpose(components.map((c) => ({ scale: c.scale, values: input.deviations(c.name)[key] ?? [] })));
	const gdp = total('qBNP');
	const saldo = total('saldo2bnp');
	const shown = (values: (number | null)[], year: number): string => {
		const value = values[year - input.yearStart];
		if (value == null) throw new Error(`${p.id}: no value in ${year}, cannot build a share card`);
		return signedDa(daShown.format(value), value);
	};
	const years = [input.firstYear + 5, LONG_RUN];
	const [gdpNear, gdpFar] = years.map((y) => shown(gdp, y));
	const [saldoNear, saldoFar] = years.map((y) => shown(saldo, y));
	const from = input.firstYear - 1;
	return {
		image: `forslag-${p.id}.png`,
		imageAlt:
			`${p.titleDa} regnet i MAKRO: BNP ${gdpNear} pct. i ${years[0]} og ${gdpFar} pct. i ${years[1]}, ` +
			`offentlig saldo ${saldoNear} pct. af BNP i ${years[0]} og ${saldoFar} pct. af BNP i ${years[1]}.`,
		kicker: `${statusDa(p.status)} · ${proposalDateDa(p.date)} · afvigelse fra grundforløbet`,
		headline: p.titleDa,
		subline: p.proposerDa,
		sparkline: Array.from({ length: SPARKLINE_YEARS }, (_, i) => gdp[from - input.yearStart + i] ?? null),
		sparklineLabel: `BNP, ${from}–${from + SPARKLINE_YEARS - 1}`,
		tiles: [
			{ label: `BNP i ${years[0]}`, value: gdpNear, unit: 'pct.' },
			{ label: `BNP i ${years[1]}`, value: gdpFar, unit: 'pct.' },
			{ label: `Offentlig saldo i ${years[0]}`, value: saldoNear, unit: 'pct. af BNP' },
			{ label: `Offentlig saldo i ${years[1]}`, value: saldoFar, unit: 'pct. af BNP' }
		],
		footer: `${input.modelName} · MAKROskops beregning, ikke ministeriets`
	};
}
