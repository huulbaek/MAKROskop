/** Build-time view of the proposal presets: the published ones and their share cards. Used by the
 *  prerendered /pakke/forslag/<id>/ and by scripts/og-images.ts, so the page names the picture that is
 *  drawn. Relative imports only (see scenarios.ts). */
import { listedProposals, PROPOSAL_VARIANT, type Proposal } from '../proposal';
import { proposalCard, type ProposalCard } from '../proposal-card';
import { PROPOSALS } from '../proposals';
import { readMeta, readProposalChecks, readScenario } from './scenarios';

/** The same gate the page list uses: only proposals whose joint solve is current and within 10 %. */
export function publishedProposals(): Proposal[] {
	const meta = readMeta();
	return meta.sizing ? listedProposals(PROPOSALS, meta.sizing, readProposalChecks()) : [];
}

export function publishedProposalCard(p: Proposal): ProposalCard {
	const meta = readMeta();
	if (!meta.sizing) throw new Error('meta.json has no sizing block — run etl/extract.py first');
	return proposalCard(p, meta.sizing, {
		deviations: (shock) => readScenario(`${shock}${PROPOSAL_VARIANT}`).deviations,
		yearStart: meta.yearStart,
		firstYear: meta.defaultShockYear,
		modelName: meta.model.name
	});
}
