/** Can the built pages start? SvelteKit names a global after the build (`__sveltekit_<hash>`), sets it in
 *  every page and reads it in the client scripts. The name comes from .svelte-kit/generated, which vitest,
 *  svelte-check and the dev server write too: if one of them runs during a build, pages and scripts get
 *  different names, and every page fails in kit.start with nothing interactive (makroskop-qs3.5). */
import { posix } from 'node:path';

const NAME = /__sveltekit_[a-z0-9]+/g;

/** Both maps: path relative to the build folder (forward slashes) → file text. */
export function startupProblems(pages: Map<string, string>, scripts: Map<string, string>): string[] {
	const problems: string[] = [];
	const built = new Set([...scripts.values()].flatMap((text) => text.match(NAME) ?? []));
	if (built.size !== 1) problems.push(`startup: the scripts name ${built.size} builds (${[...built].join(', ')}), expected 1`);
	const expected = [...built].join(', ');

	const other: string[] = [];
	const names = new Set<string>();
	const missing = new Map<string, string>();
	let starting = 0;
	for (const [file, html] of pages) {
		const named = new Set(html.match(NAME) ?? []);
		if (named.size === 0) continue;
		starting++;
		if (built.size === 1 && (named.size !== 1 || !named.has(expected))) {
			other.push(file);
			for (const name of named) names.add(name);
		}
		for (const m of html.matchAll(/import\("([^"]+\.js)"\)/g)) {
			const script = m[1].startsWith('/') ? m[1].slice(1) : posix.join(posix.dirname(file), m[1]);
			if (!scripts.has(script) && !missing.has(script)) missing.set(script, file);
		}
	}
	if (starting === 0) problems.push('startup: no page starts the client scripts');
	if (other.length) {
		problems.push(`${other.length} pages (${other[0]} …) cannot start: they name ${[...names].join(', ')}, the scripts ${expected}. ` +
			'Build again with no tests, svelte-check or dev server running.');
	}
	for (const [script, file] of missing) problems.push(`${file}: start script ${script} is not in the build`);
	return problems;
}
