import React, {useState} from 'react';
import {api} from './api';
import type {Row} from './types';

const reviewLabels = {
  new: 'New',
  reviewing: 'In review',
  shortlisted: 'Shortlisted',
  passed: 'Passed',
} as const;

type ReviewStatus = keyof typeof reviewLabels;
const reviewStatuses = Object.keys(reviewLabels) as ReviewStatus[];

function reviewStatus(prospect: Row): ReviewStatus {
  return prospect.review_status ?? 'new';
}

function ReviewEditor({product, prospect, refresh, close}: {
  product: string;
  prospect: Row;
  refresh: () => Promise<void>;
  close: () => void;
}) {
  const [status, setStatus] = useState<ReviewStatus>(reviewStatus(prospect));
  const [notes, setNotes] = useState<string>(prospect.review_notes ?? '');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [saved, setSaved] = useState(false);

  async function save(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setError('');
    setSaved(false);
    try {
      await api(`/products/${product}/prospects/${prospect.id}/review`, {
        method: 'PUT',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({status, notes}),
      });
      await refresh();
      setSaved(true);
    } catch (error) {
      setError(String(error));
    } finally {
      setSaving(false);
    }
  }

  return <form className="review-editor" aria-label={`Review ${prospect.company_name}`} onSubmit={save}>
    <h3>{prospect.company_name}</h3>
    <label>Review status
      <select value={status} disabled={saving} onChange={event => {
        setSaved(false);
        setStatus(event.target.value as ReviewStatus);
      }}>
        {reviewStatuses.map(value => <option key={value} value={value}>{reviewLabels[value]}</option>)}
      </select>
    </label>
    <label>Review notes
      <textarea value={notes} maxLength={4000} disabled={saving} onChange={event => {
        setSaved(false);
        setNotes(event.target.value);
      }} placeholder="Record why this prospect is a fit, what to verify, or why you passed."/>
    </label>
    <div className="actions">
      <button type="submit" disabled={saving}>{saving ? 'Saving…' : 'Save review'}</button>
      <button type="button" className="ghost" disabled={saving} onClick={close}>Close review</button>
    </div>
    {saved && <p role="status">Review saved.</p>}
    {error && <p role="alert">{error}</p>}
  </form>;
}

export function ReviewBoard({product, prospects, refresh, openProspects}: {
  product: string;
  prospects?: Row[];
  refresh: () => Promise<void>;
  openProspects: () => void;
}) {
  const [filter, setFilter] = useState<'all' | ReviewStatus>('all');
  const [query, setQuery] = useState('');
  const [selected, setSelected] = useState<number>();

  if (!product) return <section><p>Select an active product to open its review board.</p></section>;
  if (!prospects) return <section><p>Prospect reviews will appear after the product data loads.</p></section>;
  if (prospects.length === 0) return <section>
    <h2>No prospects to review</h2>
    <p>Import a prospect CSV to start your review board.</p>
    <button onClick={openProspects}>Go to prospect import</button>
  </section>;

  const counts = {new: 0, reviewing: 0, shortlisted: 0, passed: 0};
  prospects.forEach(prospect => { counts[reviewStatus(prospect)]++; });
  const search = query.trim().toLowerCase();
  const rows = prospects.filter(prospect => (
    (filter === 'all' || reviewStatus(prospect) === filter) &&
    `${prospect.company_name} ${prospect.contact_title ?? ''}`.toLowerCase().includes(search)
  ));
  const active = prospects.find(prospect => prospect.id === selected);

  return <section>
    <div className="overview-heading">
      <div>
        <h2>Prospect decisions</h2>
        <p>The CSV includes shortlisted records for this product and excludes opt-outs.</p>
      </div>
      {counts.shortlisted > 0 && <a className="button-link" href={`/api/products/${product}/shortlist.csv`} download>Export shortlist CSV</a>}
    </div>
    <dl className="workspace-stats review-counts">
      {reviewStatuses.map(status => <div key={status}>
        <dt>{reviewLabels[status]}</dt>
        <dd>{counts[status]}</dd>
      </div>)}
    </dl>
    <div className="filters">
      <label>Search reviews<input value={query} onChange={event => setQuery(event.target.value)} placeholder="Search by company or role"/></label>
      <label>Show status<select value={filter} onChange={event => setFilter(event.target.value as typeof filter)}>
        <option value="all">All statuses</option>
        {reviewStatuses.map(status => <option key={status} value={status}>{reviewLabels[status]}</option>)}
      </select></label>
    </div>
    {active && <ReviewEditor key={active.id} product={product} prospect={active} refresh={refresh} close={() => setSelected(undefined)}/>}
    {rows.length ? <div className="table"><table>
      <thead><tr><th scope="col">Company</th><th scope="col">Role</th><th scope="col">Review status</th><th scope="col">Action</th></tr></thead>
      <tbody>{rows.map(prospect => {
        const status = reviewStatus(prospect);
        return <tr key={prospect.id}>
          <td><strong>{prospect.company_name}</strong>{Boolean(prospect.do_not_contact) && <small className="review-optout">Do not contact</small>}</td>
          <td>{prospect.contact_title || '—'}</td>
          <td><span className={`status-badge review-${status}`}>{reviewLabels[status]}</span></td>
          <td><button className="tablelink" aria-label={`Review ${prospect.company_name}`} onClick={() => setSelected(prospect.id)}>Review</button></td>
        </tr>;
      })}</tbody>
    </table></div> : <p className="hint">No prospects match these filters.</p>}
  </section>;
}
