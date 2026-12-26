import { describe, expect, it } from 'vitest';
import type { Sizing } from './data';
import type { Proposal } from './proposal';
import { proposalCard } from './proposal-card';

const SIZING: Sizing = { year: 2030, vBNP: { '2025': 2900 }, snLHh2030: 3000, staticSaldoPct: { Topskat: 0.05 } };
const P: Proposal = {
	id: 'test', titleDa: 'Testforslag', proposerDa: 'Regeringen', status: 'forslag', date: '2026-12-11',
	sources: [{ labelDa: 'Aftaletekst', url: 'https://fm.dk/a' }],
	elements: [{ shock: 'Topskat', labelDa: 'Lavere topskat', kr: -2.9, priceYear: 2025, source: 0 }],
	structural: { fte: 3000, source: 0 }, financing: [], omittedDa: [], revisions: []
};
/** Topskat ×−2 and Arbejdsudbud_beskaeftigelse ×0,1. */
const series = (at: Record<number, number>) => Array.from({ length: 30 }, (_, i) => at[2025 + i] ?? (2025 + i < 2030 ? 0 : 1));
const DEVIATIONS: Record<string, Record<string, (number | null)[]>> = {
	Topskat: { qBNP: series({ 2035: -0.1, 2050: -0.15 }), saldo2bnp: series({ 2035: 0.2, 2050: 0.25 }) },
	Arbejdsudbud_beskaeftigelse: { qBNP: series({ 2035: 0.5, 2050: 0.8 }), saldo2bnp: series({ 2035: 1, 2050: 0.5 }) }
};
const card = proposalCard(P, SIZING, {
	deviations: (shock) => DEVIATIONS[shock], yearStart: 2025, firstYear: 2030, modelName: 'MAKRO Test'
});

describe('proposalCard', () => {
	it('shows GDP and the public balance for the same two years, summed over the package', () => {
		expect(card.tiles).toEqual([
			{ label: 'BNP i 2035', value: '+0,25', unit: 'pct.' },
			{ label: 'BNP i 2050', value: '+0,38', unit: 'pct.' },
			{ label: 'Offentlig saldo i 2035', value: '−0,3', unit: 'pct. af BNP' },
			{ label: 'Offentlig saldo i 2050', value: '−0,45', unit: 'pct. af BNP' }
		]);
	});
	it('names the proposal, who made it, its status and date', () => {
		expect(card.headline).toBe('Testforslag');
		expect(card.subline).toBe('Regeringen');
		expect(card.kicker).toBe('Forslag · 11. december 2026 · afvigelse fra grundforløbet');
	});
	it('says on the picture itself that the calculation is not the ministry\'s', () => {
		expect(card.footer).toBe('MAKRO Test · MAKROskops beregning, ikke ministeriets');
	});
	it('draws GDP from the year before the proposal starts, and says which years', () => {
		expect(card.sparkline).toHaveLength(16);
		expect(card.sparkline[0]).toBe(0);
		expect(card.sparkline[6]).toBeCloseTo(0.25);
		expect(card.sparklineLabel).toBe('BNP, 2029–2044');
	});
	it('has a file name of its own and an alt text with the figures', () => {
		expect(card.image).toBe('forslag-test.png');
		expect(card.imageAlt).toBe(
			'Testforslag regnet i MAKRO: BNP +0,25 pct. i 2035 og +0,38 pct. i 2050, offentlig saldo −0,3 pct. af BNP i 2035 og −0,45 pct. af BNP i 2050.'
		);
	});
	it('refuses a proposal it has no numbers for instead of drawing an empty card', () => {
		expect(() => proposalCard(P, SIZING, { deviations: () => ({}), yearStart: 2025, firstYear: 2030, modelName: 'x' }))
			.toThrow(/test/);
	});
});
