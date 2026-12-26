import { describe, expect, it } from 'vitest';
import { startupProblems } from './startup-check';

const START = '_app/immutable/entry/start.A1.js';
const APP = '_app/immutable/entry/app.B2.js';
const page = (name: string, up = '') =>
	`<script>{ ${name} = { base: "" }; Promise.all([import("${up || './'}${START}"), import("${up || './'}${APP}")]).then(([kit, app]) => kit.start(app)); }</script>`;
const scripts = new Map([[START, 'import"../chunks/C3.js"'], [APP, ''], ['_app/immutable/chunks/C3.js', 'globalThis.__sveltekit_abc123?.data']]);

describe('startupProblems (makroskop-qs3.5)', () => {
	it('accepts pages that name the same build as the scripts', () => {
		const pages = new Map([['index.html', page('__sveltekit_abc123')], ['pakke/metode/index.html', page('__sveltekit_abc123', '../../')]]);
		expect(startupProblems(pages, scripts)).toEqual([]);
	});

	it('refuses pages that name another build than the scripts, in one line', () => {
		const pages = new Map([['index.html', page('__sveltekit_zzz')], ['validering/index.html', page('__sveltekit_zzz', '../')]]);
		const problems = startupProblems(pages, scripts);
		expect(problems).toHaveLength(1);
		expect(problems[0]).toMatch(/^2 pages .*index\.html.*__sveltekit_zzz.*__sveltekit_abc123/);
	});

	it('refuses a page whose start script is not in the build', () => {
		const pages = new Map([['index.html', page('__sveltekit_abc123').replace('start.A1', 'start.OLD')]]);
		expect(startupProblems(pages, scripts)).toEqual([expect.stringMatching(/index\.html.*start\.OLD\.js/)]);
	});

	it('refuses a build in which no page starts, or whose scripts name no build', () => {
		expect(startupProblems(new Map([['index.html', '<p>only text</p>']]), scripts)).toHaveLength(1);
		expect(startupProblems(new Map([['index.html', page('__sveltekit_abc123')]]), new Map([[START, ''], [APP, '']]))).toHaveLength(1);
	});

	it('leaves pages without scripts alone when others start', () => {
		expect(startupProblems(new Map([['index.html', page('__sveltekit_abc123')], ['static.html', '<p>text</p>']]), scripts)).toEqual([]);
	});
});
