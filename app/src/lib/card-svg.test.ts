import { describe, expect, it } from 'vitest';
import { sample } from './card.fixture';
import { cardSvg, escapeXml, fitHeadline, pictureSvg, scenarioPicture, sparklinePath } from './card-svg';

describe('escapeXml', () => {
	it('escapes the five XML specials', () => {
		expect(escapeXml('a & b < c > "d" \'e\'')).toBe('a &amp; b &lt; c &gt; &quot;d&quot; &apos;e&apos;');
	});
});

const DISPLAY_EM = 0.46;
const HEADLINE_WIDTH = 690;
const fitsWidth = (lines: string[], size: number) => Math.max(...lines.map((l) => l.length * DISPLAY_EM * size)) <= HEADLINE_WIDTH;

describe('fitHeadline', () => {
	it('keeps a short headline on one 72 px line', () => {
		expect(fitHeadline('Rente +1 pct.-point')).toEqual({ size: 72, lines: ['Rente +1 pct.-point'] });
	});
	it('wraps to two lines before shrinking, and shrinks before allowing three', () => {
		const two = fitHeadline('Skattepligtige overførsler +1 pct.');
		expect(two.lines.length).toBeLessThanOrEqual(2);
		const long = fitHeadline('Offentlig beskæftigelse og offentligt varekøb +12,5 pct. i alle brancher');
		expect(long.size).toBeLessThan(72);
		expect(long.lines.length).toBeLessThanOrEqual(3);
		expect(fitsWidth(long.lines, long.size)).toBe(true);
	});
	it('shrinks a single long unbreakable word until it fits by width, not just by line count', () => {
		const { size, lines } = fitHeadline('Arbejdskraftproduktivitet +1 pct.');
		expect(size).toBeLessThan(72);
		expect(fitsWidth(lines, size)).toBe(true);
	});
	it('throws rather than silently slicing a headline that fits no size', () => {
		expect(() => fitHeadline('A'.repeat(200))).toThrow(/does not fit the card/);
	});
});

describe('sparklinePath', () => {
	it('draws a polyline through the box with the zero line inside it', () => {
		const { line, zeroY } = sparklinePath([0, -1, 1, null, 0.5], { x: 100, y: 200, w: 300, h: 100 });
		expect(line.startsWith('M100')).toBe(true);
		expect(line.split(/[ML]/).filter(Boolean)).toHaveLength(4);
		expect(zeroY).toBeGreaterThan(200);
		expect(zeroY).toBeLessThan(300);
	});
});

describe('cardSvg', () => {
	const svg = cardSvg(sample);
	it('is a 1200×630 document in the light palette', () => {
		expect(svg).toContain('<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630"');
		expect(svg).toContain('fill="#fbfbf8"');
	});
	it('carries the headline, subline, kicker, tiles and footer', () => {
		for (const text of ['>ECB-renten +0,5</text>', '>pct.-point</text>', 'Varigt stød', 'stødår 2030', '−5.500', 'personer', 'Beskæftigelse, år 1', 'BNP, år 3', '−0,6', 'Offentlig saldo, år 1', 'MAKRO 2026-June', 'makroskop.nodalit.com']) {
			expect(svg).toContain(text);
		}
	});
	it('renders each fitted headline line as its own text element', () => {
		const { lines, size } = fitHeadline(sample.headline);
		expect(lines).toHaveLength(2);
		for (const line of lines) {
			expect(svg).toContain(`font-size="${size}" font-weight="600" fill="#171d1c">${line}</text>`);
		}
		// Verify subline is positioned between last headline line and tiles (y < 420, y > last headline baseline)
		const lastHeadlineYMatch = svg.match(/<text x="72" y="(\d+)"[^>]*>pct\.-point</);
		const sublineYMatch = svg.match(/<text x="72" y="(\d+)"[^>]*>Varigt stød</);
		expect(lastHeadlineYMatch).toBeTruthy();
		expect(sublineYMatch).toBeTruthy();
		const lastHeadlineY = parseInt(lastHeadlineYMatch![1]);
		const sublineY = parseInt(sublineYMatch![1]);
		expect(sublineY).toBeGreaterThan(lastHeadlineY);
		expect(sublineY).toBeLessThan(420);
	});
	it('renders a missing tile value as an en dash and escapes text', () => {
		expect(svg).toContain('>–<');
		expect(cardSvg({ ...sample, headline: 'A & B' })).toContain('A &amp; B');
	});
});

describe('pictureSvg', () => {
	const picture = scenarioPicture(sample);
	const sublines = (svg: string) => [...svg.matchAll(/<text x="72" y="(\d+)" font-family="IBM Plex Sans" font-size="(\d+)" fill="#67746f">/g)]
		.map((m) => ({ y: Number(m[1]), size: Number(m[2]) }))
		.filter((t) => t.y < 420);
	it('spreads four tiles evenly over the width', () => {
		const tile = { label: 'BNP i 2035', value: '+0,25', unit: 'pct.' };
		const svg = pictureSvg({ ...picture, tiles: [tile, tile, tile, tile] });
		expect([...svg.matchAll(/<text x="(\d+)" y="510"/g)].map((m) => Number(m[1]))).toEqual([72, 336, 600, 864]);
	});
	it('wraps a long subline into smaller lines that end above the tiles', () => {
		const long = 'Regeringen (S, V, M), Danmarksdemokraterne, Det Konservative Folkeparti, Radikale Venstre og Nye Borgerlige';
		const lines = sublines(pictureSvg({ ...picture, headline: 'Personskattereform 2025/26', subline: long }));
		expect(lines.length).toBe(2);
		expect(Math.max(...lines.map((l) => l.y))).toBeLessThan(385);
		expect(sublines(pictureSvg(picture))).toEqual([{ y: 340, size: 26 }]);
	});
	it('throws when the subline cannot fit above the tiles', () => {
		expect(() => pictureSvg({ ...picture, subline: 'Et meget langt navn '.repeat(20).trim() })).toThrow(/does not fit the card/);
	});
});
