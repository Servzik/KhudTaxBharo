'use strict';
// The "?" beside each line of the calculation: what the line is, the sum behind it in both regimes, and the law.
// rows() gives [label, amount] pairs that add up to the line (tests/test_explain.py checks that they do).
// Write section numbers as in the 1961 Act, such as 80C: guided.js puts the new Act's number beside them for the years that need it.
// With facts: true the rows are only what the line was worked out from, and a text is shown as it is.
const EXPLAIN = (() => {
  const N = x => Number(x || 0);
  const pct = x => `${+(N(x) * 100).toFixed(2)}%`;
  const money = x => inr(x);
  const sum = rows => rows.reduce((t, [, v]) => t + v, 0);
  // What is left after the rows. Used only where the law itself rounds or limits a figure.
  const rest = (rows, amount, label) => { const left = amount - sum(rows); return Math.abs(left) >= 0.005 ? [...rows, [label, left]] : rows; };
  const GAINS = {
    stcg_111a: 'Shares and equity funds held up to 1 year', ltcg_112a: 'Shares and equity funds held over 1 year', stcg_other: 'Other things sold within the short term',
    ltcg_other: 'Other things held for the long term', foreign_stcg: 'Foreign shares held up to 2 years', foreign_ltcg: 'Foreign shares held over 2 years',
  };
  const ROUNDED = 'Rounded to the nearest ₹10';

  return {
    salary: {
      name: 'Income from salary', what: 'Your salary for the year, after the amounts you may take off before tax.',
      rows: ({ i }) => [['Your salary', N(i.gross)], ['Standard deduction, which everyone with a salary or pension gets', -N(i.standard_deduction)],
        ['House rent allowance (HRA) that is free of tax', -N(i.HRA_exemption)], ['Professional tax', -N(i.professional_tax)]],
    },
    business: {
      name: 'Income from work or business', what: 'What your freelance work, business or trading earned, after costs and losses.',
      rows: ({ i, amount }) => {
        const other = [['Business income, from your turnover', N(i['44AD_income'])], ['Goods vehicles', N(i['44AE_income'])], ['F&O profit or loss', N(i['F&O'])],
          ['Intraday profit or loss', N(i.intraday)], ['Trading costs', -N(i.trading_expenses)],
          ['Loss moved out, to use elsewhere or in later years', N(i.business_loss) + N(i.speculative_loss)],
          ['Losses from earlier years', -N(i.bf_business_used) - N(i.bf_speculative_used)]];
        const work = i.method === 'actual' ? [['What you were paid', N(i.gross_receipts)], ['Your costs', -N(i.expenses)]]
          : i.method === '44ada' ? [[`Counted from the ${money(i.gross_receipts)} you were paid: half, or more if you chose to show more`, amount - sum(other)]] : [];
        return [...work, ...other];
      },
    },
    house_property: {
      name: 'House property, before limits', what: 'Rent you received, after a fixed 30% for repairs and the interest on your home loan.',
      rows: ({ i, amount }) => {
        const rent = Math.max(0, N(i.gross_annual_value) - N(i.municipal_tax));
        const rows = [['Rent for the year, after municipal tax', rent], ['30% off for repairs', -rent * 0.3], ['Loan interest on the house you let out', -N(i.let_interest)]];
        return N(i.self_interest) ? rest(rows, amount, 'Loan interest on the home you live in, up to the limit') : rows;
      },
    },
    hp_allowed: {
      name: 'House property', what: 'What your houses add to your income, or take off it if the loan interest was more than the rent.',
      rows: ({ i, amount }) => rest([['Rent, after repairs and loan interest', N(i.property_result)], ['Loss from earlier years', -N(i.loss_brought_forward_used)]], amount, 'Loss that cannot be used this year'),
    },
    other_sources: {
      name: 'Interest, dividends and other income', what: 'Income that isn’t from a job, a business, a house or a sale.',
      rows: ({ i, amount, result }) => {
        const rows = [['Savings account interest', N(i.savings_interest)], ['Fixed deposit interest', N(i.deposit_interest)], ['Other interest', N(i.other_interest)], ['Dividends', N(i.dividends)],
          ['Foreign dividends', N(i.foreign_dividends)], ['Family pension', N(i.family_pension)], ['Anything else', N(i.other_income)], ['Dividends with their own tax rate, counted separately', -N(result.flat_dividends)]];
        return N(i.family_pension) ? rest(rows, amount, 'Part of the family pension that is free of tax') : rows;
      },
    },
    capital_gains: {
      name: 'Profit from things you sold', what: 'Your profit from selling shares, funds, property or gold, after losses are taken off.',
      rows: ({ i }) => Object.entries(GAINS).map(([k, label]) => [label, N(i.categories?.[k])]),
      notes: ({ i }) => { const short = N(i.losses?.carry_forward_short), long = N(i.losses?.carry_forward_long); return short || long ? [`Losses you can still use in later years: ${[short && `${money(short)} short-term`, long && `${money(long)} long-term`].filter(Boolean).join(' and ')}.`] : []; },
    },
    business_losses: {
      name: 'Business loss taken off other income', what: 'A business loss can reduce your other income, but never your salary. The rest waits for later years.',
      rows: ({ i }) => [['Business loss used this year', N(i.set_off_against_other_heads)]],
      notes: ({ i }) => { const b = N(i.business_loss_carried_forward), s = N(i.speculative_loss_carried_forward); return [b && `${money(b)} of business loss is left for later years.`, s && `${money(s)} of intraday loss is left for later years.`].filter(Boolean); },
    },
    deductions: {
      name: 'Deductions', what: 'Savings and payments the law lets you take off your income. The old regime allows many; the new one allows very few.',
      rows: ({ i, amount }) => {
        const rows = [['Your employer’s payment to your NPS', N(i.employer_nps)], [`PF, insurance, ELSS and similar (80C)`, N(i['80C'])], [`Your own extra payment to NPS (80CCD)`, N(i['80CCD(1B)'])],
          [`Health insurance for you and your family (80D)`, N(i['80D_self'])], [`Health insurance for your parents (80D)`, N(i['80D_parents'])], [`Education loan interest (80E)`, N(i['80E'])],
          [`Donations (80G)`, N(i['80G_reviewed'])], [`Bank interest that is free of tax (80TTA or 80TTB)`, N(i['80TTA/TTB'])]];
        return sum(rows) > amount ? rest(rows, amount, 'More than your income, so it can’t be used') : rows;
      },
    },
    total_income: {
      name: 'Total taxable income', what: 'Everything you earned, minus what you may take off. Your tax is worked out from this amount.',
      rows: ({ i, amount, line, result }) => {
        const house = line('hp_allowed'), before = N(i.before_rounding);
        const rows = [['Salary, after the standard deduction', line('salary')], ['Work or business', line('business')], ['House property', Math.max(0, house)], ['Interest, dividends and other income', line('other_sources')],
          ['Profit from things you sold', line('capital_gains')], ['Crypto, winnings and other income with its own flat rate', N(i.VDA_and_winnings)],
          ['Business loss', -line('business_losses')], ['House loan loss', Math.min(0, house) + N(result.house_loss_not_absorbed)], ['Deductions', -line('deductions')]];
        return [...rows, [ROUNDED, amount - before]];
      },
    },
    normal_tax: {
      name: 'Tax at slab rates', what: 'Your income is taxed in steps. A higher rate applies only to the part of your income inside that step, never to all of it.', apart: true,
      rows: ({ i, amount, rules }) => {
        const income = N(i.ordinary_taxable_income), rows = [];
        let from = 0;
        for (const [to, rate] of rules[0].value) {
          const part = Math.min(income, to === null ? Infinity : N(to)) - from;
          if (part > 0) rows.push([`${from ? 'Next' : 'First'} ${money(part)} ${N(rate) ? `at ${pct(rate)}` : 'is free of tax'}`, part * N(rate)]);
          if (to === null || income <= N(to)) break;
          from = N(to);
        }
        return i.partial_integration ? rest(rows, amount, 'Extra, because farm income raises your rate') : rows;
      },
      notes: ({ line }) => line('special_tax') ? ['Share profits, crypto and winnings have their own rates, so they are not in these steps.'] : [],
    },
    special_tax: {
      name: 'Tax on share profits, crypto and winnings', what: 'Some income has its own flat rate, whatever your slab is.',
      rows: ({ i, rule }) => { const t = i.tax_by_category || {}; return [[`Shares and equity funds held up to 1 year, ${pct(rule('stcg_111a_rate'))}`, N(t['111A'])],
        [`Shares and equity funds held over 1 year, ${pct(rule('ltcg_rate'))} on the profit above ${money(rule('ltcg_112a_exemption'))}`, N(t['112A'])], [`Other long-term profit, usually ${pct(rule('ltcg_rate'))}`, N(t['112'])],
        [`Crypto, ${pct(rule('vda_rate'))}`, N(t.VDA)], [`Lottery and game winnings, ${pct(rule('winnings_rate'))}`, N(t.winnings)], ['Dividends, at the flat rate for people living abroad', N(t['115A'])]]; },
      notes: ({ i, amount }) => Object.values(i.after_basic_exemption || {}).some(v => N(v) > 0) && !amount ? ['Your profit is within the amount that is free of tax.'] : [],
    },
    rebate: {
      name: 'Rebate', what: 'A discount that cancels income tax for people whose income is under a limit.', facts: true, total: 'Tax cancelled',
      rows: ({ i, regime, rule }) => [['Your income for this test', N(regime === 'new' ? i.slab_income : i.total_income)], ['Income limit', N(rule(`rebate_${regime}_threshold`))], ['Tax at slab rates', N(i.normal_tax)]],
      notes: ({ i, amount, regime, rule, profile }) => {
        const income = N(regime === 'new' ? i.slab_income : i.total_income), limit = N(rule(`rebate_${regime}_threshold`)), R = regime === 'new' ? 'New regime' : 'Old regime';
        if (profile.residency === 'NR') return ['Only people who live in India get the rebate.'];
        if (!N(i.normal_tax) && !amount) return [`${R}: there was no slab tax to cancel.`];
        if (income <= limit) return [amount >= N(i.normal_tax) ? `${R}: your income is within the limit, so all the tax at slab rates is cancelled.` : `${R}: your income is within the limit, so up to ${money(rule(`rebate_${regime}_cap`))} of tax is cancelled.`];
        return [amount ? `${R}: your income is just over the limit. The tax is cut so that you don’t lose more than you earned above it.` : `${R}: your income is over the limit, so there is no rebate.`];
      },
    },
    surcharge: {
      name: 'Surcharge', what: 'An extra charge on the tax itself, only for people whose income is over ₹50 lakh.', facts: true,
      rows: ({ i }) => [['Income tax, after the rebate', N(i.base_tax)], ['Surcharge rate', pct(i.rate)], ['Taken off, so a small rise in income never costs more than it brings', N(i.marginal_relief)]],
    },
    cess: {
      name: 'Health and education cess', what: 'A small charge added to everyone’s income tax.', facts: true,
      rows: ({ i, rule }) => [['Income tax, after the rebate', N(i.income_tax_after_rebate)], ['Surcharge', N(i.surcharge)], ['Cess rate', pct(rule('cess'))]],
    },
    annual_tax: {
      name: 'Tax for the year', what: 'All the income tax on this year’s income, before counting what you have already paid.',
      rows: ({ i, line }) => [['Tax at slab rates', line('normal_tax')], ['Tax on share profits, crypto and winnings', line('special_tax')], ['Rebate', -line('rebate')], ['Surcharge', N(i.surcharge)], ['Health and education cess', N(i.cess)]],
    },
    foreign_credit: {
      name: 'Tax already paid abroad', what: 'If another country taxed the same income, India takes that off. You get the smaller of the two taxes.', facts: true,
      rows: ({ i }) => [['Tax taken abroad', N(i.overseas_tax_entered) || (i.claims || []).reduce((t, c) => t + N(c.foreign_tax_inr), 0)], ['Foreign income', N(i.foreign_income)], ['Indian tax on that income', N(i.indian_tax_on_foreign_income)]],
    },
    relief_89: {
      name: 'Relief for salary arrears', what: 'If old salary arrived late and pushed up this year’s tax, this takes the extra tax off.', facts: true,
      rows: ({ i }) => [['Tax this year, with the arrears', N(i.tax_this_year_with_arrears)], ['Tax this year, without them', N(i.tax_this_year_without_arrears)],
        ['Extra tax if you had been paid on time', (i.earlier_years || []).reduce((t, y) => t + N(y.extra), 0)]],
      notes: ({ i, amount }) => N(i.computed) > amount && i.form10e !== 'yes' ? [`You can get up to ${money(i.computed)}, but only after you send the arrears form (Form 10E) on the portal.`] : [],
    },
    payments: {
      name: 'Tax already paid', what: 'Tax that has already reached the government in your name.',
      rows: ({ i }) => [['Taken by your employer, bank and others (TDS)', N(i.tds)], ['Collected when you paid for something (TCS)', N(i.tcs)], ['Advance tax you paid during the year', N(i.advance_tax)], ['Tax you paid before filing', N(i.self_assessment)]],
    },
    interest_234a: {
      name: 'Interest for filing late', what: 'Charged for each month, or part of a month, after the last date to file, on tax that was still unpaid.', facts: true,
      rows: ({ i, rule }) => [['Tax unpaid on the last date', N(i.unpaid_on_due_date)], ['Last date to file', fmtDate(i.due_date)], ['Filing on', fmtDate(i.filing_date)], ['Interest for each month', pct(rule('interest_rate'))]],
    },
    interest_234b: {
      name: 'Interest for too little advance tax', what: 'If you owe ₹10,000 or more after TDS, 90% of it should be paid by 31 March. Interest runs each month on what wasn’t.', facts: true,
      rows: ({ i, rule }) => [['Tax for the year, after TDS', N(i.assessed_tax)], ['Advance tax you paid', N(i.advance_tax)], ['Interest for each month', pct(rule('interest_rate'))]],
    },
    interest_234c: {
      name: 'Interest for late advance tax', what: 'If you owe ₹10,000 or more after TDS, it is due in parts during the year. Each part that was short or late adds some interest.',
      rows: ({ i, filed }) => (i.instalments || []).filter(x => x.due <= filed).map(x => [`${pct(x.cumulative_fraction)} of the tax was due by ${fmtDate(x.due)}`, N(x.interest)]),
    },
    fees: {
      name: 'Late fees', what: 'A fixed fee for filing after the last date, or for correcting a return very late.',
      rows: ({ i }) => [['Fee for filing late', N(i.late_fee)], ['Fee for correcting late', N(i.revision_fee)]],
    },
    balance: {
      name: 'Left to pay, or refund', what: 'Your tax for the year, plus any interest and fees, minus what is already paid. A minus sign means money comes back to you.',
      rows: ({ i, amount, line }) => rest([['Tax for the year', N(i.annual_tax)], ['Tax already paid abroad', -N(i.foreign_credit)], ['Relief for salary arrears', -line('relief_89')], ['Interest', N(i.interest)], ['Late fees', N(i.fees)],
        ['Tax already paid', -N(i.payments)]], amount, ROUNDED),
    },
    additional_tax_140b: {
      name: 'Extra tax for an updated return', what: 'The price of correcting a return after the normal dates have passed. It grows the longer you wait.', facts: true,
      rows: ({ i }) => [['Tax still to pay', N(i.tax_payable)], ['Interest', N(i.interest)], ['Extra tax rate', pct(i.rate)]],
    },
    balance_updated: {
      name: 'To pay before you file the updated return', what: 'Everything due on the updated return. It has to be paid before you can file it.',
      rows: ({ i, amount }) => rest([['Tax still to pay', N(i.tax)], ['Interest', N(i.interest)], ['Late fee', N(i.fee)], ['Extra tax for updating', N(i.additional)], ['Already paid for this', -N(i.paid)]], amount, ROUNDED),
    },
  };
})();
const lineName = (id, line) => EXPLAIN[id]?.name || line?.label || '';

// "Sections 211 and 234C of the Income-tax Act, 1961". A reference the rules mark as not yet matched to the new Act is never shown.
function lawName(rule, newAct) {
  const clean = s => /UNVERIFIED/i.test(s || '') ? '' : s || '';
  const said = (newAct && clean(rule.legal_2025)) || clean(rule.legal_1961), old = clean(rule.legal_1961), parts = said.split(' / ');
  if (!said) return '';
  const act = newAct && clean(rule.legal_2025) ? '2025' : '1961';
  if (!parts.every(p => /^\d/.test(p))) return parts.map(p => /^\d/.test(p) ? `Section ${p}` : p).join(' and ');
  const list = parts.length > 1 ? `Sections ${parts.slice(0, -1).join(', ')} and ${parts.at(-1)}` : `Section ${said}`;
  return `${list} of the Income-tax Act, ${act}${act === '2025' && old && old !== said ? ` (old ${old})` : ''}`;
}

function explainLine(id, regime, result, profile) {
  const r = result.regimes[regime], found = key => r.trace.find(x => x.id === key), line = found(id), e = EXPLAIN[id] || {}, newAct = profile.period.startsWith('ty');
  const c = {
    i: line.inputs || {}, amount: Number(line.amount), rules: line.rules, regime, profile, result: r, filed: found('interest_234a')?.inputs.filing_date || '9999',
    line: key => Number(found(key)?.amount || 0), rule: key => line.rules.find(x => x.id === key)?.value,
  };
  const rows = (e.rows?.(c) || []).map(([label, v]) => [label, typeof v === 'number' && Math.abs(v) < 0.005 ? 0 : v]), notes = [...(e.notes?.(c) || [])], law = [];
  if (!e.facts && rows.length && c.amount === 0 && rows.reduce((t, [, v]) => t + v, 0) < -0.5) notes.push('It can’t go below zero, so it counts as ₹0.');
  for (const rule of line.rules) {
    const text = lawName(rule, newAct);
    if (text && !law.some(x => x.text === text)) law.push({ text, url: rule.source_url, waiting: rule.status !== 'verified' });
  }
  return { name: lineName(id, line), what: e.what || 'This amount comes from the answers and papers you gave.', facts: !!e.facts, rows, notes, law };
}

showWhy = id => {
  const all = state.result, chosen = all.comparison_choice === 'old' ? 'old' : 'new', both = ['new', 'old'].filter(r => all.regimes[r]?.trace.some(x => x.id === id));
  if (!both.length) return;
  const e = Object.fromEntries(both.map(r => [r, explainLine(id, r, all, state.data.profile)])), total = r => Number(all.regimes[r].trace.find(x => x.id === id).amount);
  const show = v => typeof v === 'string' ? esc(v) : v < 0 ? '− ' + inr(-v) : inr(v), title = r => `${r === 'new' ? 'New' : 'Old'} regime${r === chosen ? ' ✓' : ''}`, spec = EXPLAIN[id] || {};
  const sumName = spec.total || lineName(id, all.regimes[both[0]].trace.find(x => x.id === id));
  const table = (regimes, heads) => {
    const labels = [...new Set(regimes.flatMap(r => e[r].rows.map(([label]) => label)))], at = (r, label) => e[r].rows.find(x => x[0] === label)?.[1];
    const rows = spec.apart ? labels : labels.filter(label => regimes.some(r => at(r, label)));      // a line that is nothing in both regimes only gets in the way
    return `<div class="table-wrap"><table class="statement-table why-table">${heads ? `<thead><tr><th><span class="sr-only">Step</span></th>${regimes.map(r => `<th class="numeric">${title(r)}</th>`).join('')}</tr></thead>` : ''}<tbody>${
      rows.map(label => `<tr><td>${esc(label)}</td>${regimes.map(r => `<td class="numeric">${show(at(r, label) ?? 0)}</td>`).join('')}</tr>`).join('')}<tr class="st-total"><td>${esc(sumName)}</td>${regimes.map(r => `<td class="numeric">${show(total(r))}</td>`).join('')}</tr></tbody></table></div>`;
  };
  const same = both.length === 1 || JSON.stringify([e.new.rows, total('new')]) === JSON.stringify([e.old.rows, total('old')]);
  const body = same ? table([both[0]], false) : spec.apart ? both.map(r => `<h3>${title(r)}</h3>${table([r], false)}`).join('') : table(both, true);
  const notes = [...new Set(both.flatMap(r => e[r].notes))], law = both.flatMap(r => e[r].law).filter((x, n, list) => list.findIndex(y => y.text === x.text) === n);
  const open = (all.actions || all.blockers || []).length;
  modal(esc(e[both[0]].name), `<p class="why-what">${esc(e[both[0]].what)}</p>${body}${notes.length ? `<ul class="why-notes">${notes.map(n => `<li>${esc(n)}</li>`).join('')}</ul>` : ''}${
    law.length ? `<details class="quiet-details"><summary>The law behind this</summary><ul class="why-law">${law.map(x => `<li><a href="${esc(x.url)}" target="_blank" rel="noopener noreferrer">${esc(x.text)}</a>${x.waiting ? ' <small>Waiting for this year’s official form</small>' : ''}</li>`).join('')}</ul></details>` : ''}${
    open ? `<p class="muted small">This can still change. You have ${open} thing${open === 1 ? '' : 's'} left to finish.</p>` : ''}`);
};
