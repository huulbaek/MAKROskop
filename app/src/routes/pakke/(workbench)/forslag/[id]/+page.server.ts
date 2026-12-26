import { error } from '@sveltejs/kit';
import type { EntryGenerator, PageServerLoad } from './$types';
import type { PageHead } from '$lib/frontpage';
import { proposalDescriptionDa } from '$lib/proposal';
import { publishedProposalCard, publishedProposals } from '$lib/server/proposals';
import { readMeta } from '$lib/server/scenarios';

export const prerender = true;

export const entries: EntryGenerator = () => publishedProposals().map((p) => ({ id: p.id }));

export const load: PageServerLoad = ({ params }) => {
	const p = publishedProposals().find((x) => x.id === params.id);
	if (!p) error(404, 'Ukendt forslag');
	const card = publishedProposalCard(p);
	const head: PageHead = {
		title: `${p.titleDa} regnet i MAKRO · MAKROskop`,
		description: proposalDescriptionDa(p, readMeta().sizing!),
		image: { file: card.image, alt: card.imageAlt }
	};
	return { proposalId: p.id, head };
};
