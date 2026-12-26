import type { Proposal } from './proposal';

/** Published proposals as the Finance Ministry or the tax ministry costed them (makroskop-48o). Figures are copied
 *  verbatim from the sources; scales are computed (proposal.ts), never written here. Inclusion
 *  rule and method: /pakke/metode/. Ordered by date.
 *  Shortlist research and the owner's gate: docs/superpowers/specs/2026-09-28-proposal-shortlist.md. */
export const PROPOSALS: Proposal[] = [
	{
		id: 'personskattereform-2025',
		titleDa: 'Personskattereform 2025/26',
		proposerDa:
			'Regeringen (S, V, M), Danmarksdemokraterne, Det Konservative Folkeparti, Radikale Venstre og Nye Borgerlige',
		status: 'vedtaget',
		date: '2023-12-14',
		sources: [
			{
				// [A]
				labelDa: 'Aftale om Reform af personskat, 14. december 2023 (Tabel 7, s. 9)',
				url: 'https://fm.dk/media/aqgjhsug/aftale-om-reform-af-personskat-a.pdf'
			},
			{
				// [B]
				labelDa: 'L 138 (2023-24) som fremsat, almindelige bemærkninger (Tabel 6)',
				url: 'https://www.ft.dk/samling/20231/lovforslag/l138/20231_l138_som_fremsat.htm'
			},
			{
				// [C]
				labelDa: 'L 138 svar på spm. 2, finansministeren, 1.-2. maj 2024 (s. 1)',
				url: 'https://www.ft.dk/samling/20231/lovforslag/L138/spm/2/svar/2044703/2859698.pdf'
			},
			{
				// [D]
				labelDa: 'L 138 svar på spm. 1, finansministeren, 1. maj 2024 (Tabel 1, Anm. 1)',
				url: 'https://www.ft.dk/samling/20231/lovforslag/L138/spm/2/svar/2044703/2859699.pdf'
			}
		],
		// Umiddelbar provenuvirkning, 2023-niveau, fuldt indfaset 2030, [A] Tabel 7 s. 9 / [B] Tabel 6.
		elements: [
			{
				shock: 'Beskaeftigelsesfradrag',
				labelDa: 'Forhøjelse af beskæftigelsesfradraget',
				kr: -6.8,
				priceYear: 2023,
				source: 0
			},
			{
				shock: 'Beskaeftigelsesfradrag',
				labelDa: 'Det ekstra beskæftigelsesfradrag for enlige forsørgere',
				kr: -0.5,
				priceYear: 2023,
				source: 0,
				mappedDa: 'MAKRO har ét beskæftigelsesfradrag; regnet som det generelle fradrag med samme provenu'
			},
			{
				shock: 'Beskaeftigelsesfradrag',
				labelDa: 'Nyt ekstra beskæftigelsesfradrag til seniorer',
				kr: -0.215,
				priceYear: 2023,
				source: 0,
				mappedDa: 'Målrettet seniorer; i MAKRO regnet som det generelle beskæftigelsesfradrag med samme provenu'
			},
			{
				shock: 'Topskat',
				labelDa: 'Ny mellemskat samt ny topskat',
				kr: -3.7,
				priceYear: 2023,
				source: 0,
				mappedDa: 'MAKRO har i denne udgave ét topskattetrin; regnet som topskat med samme provenu'
			},
			{
				shock: 'Topskat',
				labelDa: 'Ny top-topskat',
				kr: 1.0,
				priceYear: 2023,
				source: 0,
				mappedDa: 'MAKRO har i denne udgave ét topskattetrin; regnet som topskat med samme provenu'
			}
		],
		// 5.300 fuldtidspersoner i alt ([A] s. 10; [B] Tabel 6) minus seniorpræmiens 100 ([B] Tabel 6),
		// som ikke har noget MAKRO-instrument og derfor er udeladt (se omittedDa).
		structural: { fte: 5300 - 100, source: 1 },
		// 6,7 mia. kr. (2024-priser) i 2026, finansieret via råderummet ([C] s. 1), fordelt 1/3 realt
		// offentligt varekøb og 2/3 offentlig beskæftigelse — Finansministeriets egen konvention ([D] Anm. 1).
		financing: [
			{
				shock: 'Offentlig_varekoeb',
				labelDa: 'Lavere offentligt forbrug – realt offentligt varekøb',
				kr: 6.7 / 3,
				split: { of: 6.7, fractionDa: '1/3' },
				priceYear: 2024,
				source: 2,
				mappedDa: 'Fordelt med 1/3 offentligt varekøb og 2/3 offentlig beskæftigelse som i Finansministeriets svar på L 138, spm. 1 (anm. 1)'
			},
			{
				shock: 'Offentlig_Beskaeftigelse',
				labelDa: 'Lavere offentligt forbrug – offentlig beskæftigelse',
				kr: (6.7 * 2) / 3,
				split: { of: 6.7, fractionDa: '2/3' },
				priceYear: 2024,
				source: 2,
				mappedDa: 'Fordelt med 1/3 offentligt varekøb og 2/3 offentlig beskæftigelse som i Finansministeriets svar på L 138, spm. 1 (anm. 1)'
			}
		],
		omittedDa: [
			'Seniorpræmien (−0,23 mia. kr., 100 fuldtidspersoner) er en skattefri engangspræmie uden noget MAKRO-instrument, så den strukturelle række er 5.200 af reformens 5.300 fuldtidspersoner.',
			'Bundfradraget i boafgiften (−0,16 mia. kr.) og tillægsboafgiften ved arv til søskende (−0,04 mia. kr.) er udeladt, da MAKRO ikke har nogen boafgift.',
			'Bonus til udsatte unge uden uddannelse eller beskæftigelse (−0,055 mia. kr.) er udeladt, da der ikke findes noget passende instrument i MAKRO.'
		],
		revisions: []
	},
	{
		id: 'skattereform-2026',
		titleDa: 'Skattereform 2026 – det første lovudkast',
		proposerDa: 'Regeringen (S, SF, M, RV) og Dansk Folkeparti',
		status: 'forslag',
		date: '2026-12-11',
		sources: [
			{
				// [A] Høring 71954, 11. december 2026 – 11. januar 2027, https://hoeringsportalen.dk/Hearing/Details/71954
				labelDa: 'Udkast til lovforslag om skattereform, Skatte- og Vækstministeriet, 11. december 2026 (afsnit 3.1, s. 31-37)',
				url: 'https://hoeringsportalen.dk/Hearing/87fe091d-7566-45eb-b3be-267fc5978954/Documents/215809/Lovforslag%20om%20skattereform.pdf'
			},
			{
				// [B]
				labelDa: 'Faktaark om aftalens provenu, Skatte- og Vækstministeriet, november 2026 (Tabel 1)',
				url: 'https://svmn.dk/media/volcsvze/faktaark-provenumaessige-konsekvenser-tilgaengelig-version.pdf'
			},
			{
				// [C]
				labelDa: 'Faktaark om aftalens arbejdsudbud og BNP, Skatte- og Vækstministeriet, november 2026 (Tabel 1)',
				url: 'https://svmn.dk/media/bgddvzip/faktaark-arbejdsudbud-og-bnp-virkninger-tilgaengelig-version.pdf'
			}
		],
		// Umiddelbar virkning, 2027-niveau, finansår 2030 (fuldt indfaset), [A] tabel 3.1.1.1-3.1.4.1.
		elements: [
			{
				shock: 'Topskat',
				labelDa: 'Afskaffelse af mellemskatten',
				kr: -4.4,
				priceYear: 2027,
				source: 0,
				mappedDa: 'MAKRO har i denne udgave ét topskattetrin og reglerne fra før 2026; regnet som lavere topskat med samme provenu'
			},
			{
				shock: 'Selskabsskat',
				labelDa: 'Nedsættelse af selskabsskatten fra 22 til 19 pct.',
				kr: -10.3,
				priceYear: 2027,
				source: 0,
				mappedDa: 'MAKRO har én sats for alle brancher, også den finansielle sektor, som udkastet holder uden for. Bl.a. derfor svarer provenuet til en mindre satsnedsættelse i MAKRO end udkastets 3 pct.-point'
			},
			{
				shock: 'Selskabsskat',
				labelDa: 'Tilsvarende nedsættelse af virksomhedsskatten',
				kr: -0.7,
				priceYear: 2027,
				source: 0,
				mappedDa: 'Følger selskabsskattesatsen i MAKRO. Udkastet skønner, at virkningen på langt sigt er 0; her er tallet for 2030 regnet som varigt'
			},
			{
				shock: 'Aktieskat',
				labelDa: 'Højere loft for indskud på aktiesparekontoen',
				kr: -0.65,
				priceYear: 2027,
				source: 0,
				mappedDa: 'MAKRO har ingen aktiesparekonto; regnet som lavere aktieindkomstskat med samme provenu'
			},
			{
				shock: 'Aktieskat',
				labelDa: 'Højere progressionsgrænse for aktieindkomst',
				kr: -0.45,
				priceYear: 2027,
				source: 0,
				mappedDa: 'MAKRO har ingen progressionsgrænse for aktieindkomst; regnet som lavere sats med samme provenu'
			}
		],
		// Arbejdsudbud, fuldtidspersoner, [A] tabel 3.1.1: mellemskat 3.600, selskabs- og virksomhedsskat 1.250,
		// aktiesparekonto 100, progressionsgrænse 100, merfradrag -250, underskud -75 — kun de elementer, der er regnet.
		structural: { fte: 3600 + 1250 + 100 + 100 - 250 - 75, source: 0 },
		// Lovudkastets egne finansieringsinitiativer med et MAKRO-instrument, også umiddelbar virkning 2030,
		// [A] tabel 3.1.5.1 og 3.1.6.1.
		financing: [
			{
				shock: 'Selskabsskat',
				labelDa: 'Afskaffelse af merfradraget for forsøg og forskning',
				kr: 1.625,
				priceYear: 2027,
				source: 0,
				mappedDa: 'MAKRO har intet fradrag for forsøg og forskning; regnet som højere selskabsskat med samme provenu'
			},
			{
				shock: 'Selskabsskat',
				labelDa: 'Underskud kan højst fremføres i 15 år',
				kr: 0.65,
				priceYear: 2027,
				source: 0,
				mappedDa: 'MAKRO har ingen regler for fremførsel af underskud; regnet som højere selskabsskat med samme provenu'
			}
		],
		omittedDa: [
			'Kun lovudkastet er regnet, ikke hele aftalen fra november 2026. Afskaffelsen af toptopskatten og den nye hovedaktionærmodel kommer i et senere lovforslag. Reglerne om SU og dimittenddagpenge, afgifterne på bilområdet og puljerne er heller ikke i udkastet, og for dem har ministeriet kun offentliggjort provenuet efter tilbageløb og adfærd.',
			'Det meste af aftalens finansiering mangler derfor. Aftalen har finansiering for 6,55 mia. kr. i 2030 efter tilbageløb og adfærd; de to finansieringsrækker her svarer til 2,1 mia. kr. af dem. Reglerne om SU og dimittenddagpenge skønnes desuden at øge arbejdsudbuddet med 3.975 fuldtidspersoner, som heller ikke er med.',
			'Den højere arbejdsskadeafgift (+0,7 mia. kr., −50 fuldtidspersoner), den kortere momsfrist for store virksomheder (+0,175 mia. kr., −25 fuldtidspersoner) og den lavere grænse for skattefri gaver (+0,15 mia. kr.) er i udkastet, men udeladt, da MAKROskop ikke har noget passende instrument.'
		],
		revisions: []
	}
];
