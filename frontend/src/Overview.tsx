import React from 'react';
import {Details} from './Details';
import type {Row} from './types';

type OverviewProps = {
  productCount?: number;
  prospectCount?: number;
  productName?: string;
  productSelection: React.ReactNode;
  status: Row;
  readiness: Row;
  latestRun?: Row;
  navigate: (tab: 'Products' | 'Prospects' | 'Review Board' | 'Intelligence' | 'Activity') => void;
};

function nextStep(productCount?: number, productName?: string, prospectCount?: number) {
  if (productCount === undefined) {
    return {title: 'Connecting to the workspace', description: 'Workspace data appears after the first successful refresh.'};
  }
  if (productCount === 0) {
    return {title: 'Set up your first product', description: 'Add product and company context before importing prospects or generating a profile.', tab: 'Products', action: 'Create a product'} as const;
  }
  if (!productName) {
    return {title: 'Choose an active product', description: 'Select a product to see its prospects and most recent pipeline run.'};
  }
  if (prospectCount === undefined) {
    return {title: 'Product selected', description: 'Prospect counts and pipeline history appear after the product data loads.'};
  }
  if (prospectCount === 0) {
    return {title: 'Bring in your prospects', description: 'Import a CSV for this product, then attach source text to a prospect.', tab: 'Prospects', action: 'Add prospects'} as const;
  }
  return {title: 'Review prospect intelligence', description: 'Choose a prospect to review its evidence or run the connected pipeline.', tab: 'Intelligence', action: 'Open intelligence'} as const;
}

function modelState(ollama: Row | undefined, readiness: Row) {
  if (ollama?.state === 'slow') {
    return {label: 'Slow response', tone: 'attention', detail: ollama.message ?? 'Ollama may still be loading the model.'};
  }
  if (ollama?.state === 'unavailable') {
    return {label: 'Unreachable', tone: 'attention', detail: 'Start the local Ollama server, then refresh the workspace.'};
  }
  if (ollama?.state === 'error' || readiness.ollama_error) {
    return {label: 'Status unavailable', tone: 'attention', detail: ollama?.message ?? 'The installed model list could not be checked.'};
  }
  if (readiness.selected_installed === false) {
    return {label: 'Model missing', tone: 'attention', detail: 'Install the configured model in Ollama or set DEFAULT_MODEL to an installed tag.'};
  }
  if (readiness.selected_installed === true) {
    return {label: 'Model installed', tone: 'positive', detail: 'Ollama lists the configured model. Embeddings and workflow execution are checked separately.'};
  }
  return {label: 'Not checked', tone: 'neutral', detail: 'Model status appears after the service responds.'};
}

const stageNames: Record<string, string> = {
  profile: 'Business profile',
  icp: 'Ideal customer profile',
  research: 'Prospect research',
  signals: 'Buying signals',
  problem: 'Problem hypothesis',
  score: 'Qualification score',
  email: 'Outreach draft',
};

const pipelineStatuses: Record<string, {label: string; tone: string}> = {
  queued: {label: 'Queued', tone: 'neutral'},
  running: {label: 'Running', tone: 'active'},
  done: {label: 'Completed', tone: 'positive'},
  failed: {label: 'Failed', tone: 'attention'},
};

function PipelineStatus({status}: {status: string}) {
  const {label, tone} = pipelineStatuses[status] ?? {label: 'Unknown', tone: 'neutral'};
  return <span className={`status-badge ${tone}`}>{label}</span>;
}

export function Overview({productCount, prospectCount, productName, productSelection, status, readiness, latestRun, navigate}: OverviewProps) {
  const {title, description, tab, action} = nextStep(productCount, productName, prospectCount);
  const model = modelState(status.ollama, readiness);
  const steps: Row[] = latestRun?.steps ?? [];
  const completed = steps.filter(step => step.status === 'done').length;
  const metrics = [
    {label: 'Products', value: productCount},
    {label: 'Prospects in active product', value: prospectCount},
    {label: 'Queued tasks', value: status.queue?.queued},
    {label: 'Running tasks', value: status.queue?.running},
    {label: 'Failed tasks', value: status.queue?.failed},
  ];

  return <>
    <div className="eyebrow">LOCAL SALES INTELLIGENCE</div>
    <h1>Sales workspace</h1>
    <p className="lede">Research prospects, record your decisions, and build a product-specific shortlist.</p>
    <div className="overview-grid">
      <section className="workspace-next">
        <small>NEXT STEP</small>
        <h2>{title}</h2>
        <p>{description}</p>
        {Boolean(productCount) && productSelection}
        {tab && <div className="actions">
          <button onClick={() => navigate(tab)}>{action}</button>
          {Boolean(prospectCount) && <button className="review-shortcut" onClick={() => navigate('Review Board')}>Open review board</button>}
        </div>}
      </section>
      <section>
        <div className="overview-heading">
          <h2>Local AI</h2>
          <span className={`status-badge ${model.tone}`}>{model.label}</span>
        </div>
        <dl className="model-details">
          <dt>Configured model</dt>
          <dd>{readiness.selected_model ?? status.ollama?.model ?? '—'}</dd>
          <dt>Embeddings</dt>
          <dd>{readiness.embedding_status ?? 'not checked'}</dd>
        </dl>
        <p>{model.detail}</p>
        <Details title="System and model readiness" rows={Object.keys(readiness).length ? [readiness] : []}/>
      </section>
    </div>
    <section>
      <div className="overview-heading">
        <div>
          <h2>Workspace at a glance</h2>
          <p>Task counts cover the entire workspace.</p>
        </div>
        <button className="ghost overview-link" onClick={() => navigate('Activity')}>Open activity</button>
      </div>
      <dl className="workspace-stats">
        {metrics.map(({label, value}) => <div key={label}>
          <dt>{label}</dt>
          <dd>{value ?? '—'}</dd>
        </div>)}
      </dl>
    </section>
    <section className="pipeline-summary">
      <div className="overview-heading">
        <div>
          <h2>Latest pipeline run</h2>
          {productName && <p>{productName}{latestRun && ` · Run #${latestRun.id}`}</p>}
        </div>
        {latestRun && <PipelineStatus status={latestRun.status}/>}
      </div>
      {!productName && <p>Select an active product to view its pipeline history.</p>}
      {productName && prospectCount === undefined && <p>Pipeline history is not available yet.</p>}
      {prospectCount !== undefined && !latestRun && <p>No pipeline runs for this product yet. Run the connected pipeline from Intelligence.</p>}
      {steps.length > 0 && <>
        <p>{completed} of {steps.length} stages completed</p>
        <progress aria-label="Completed pipeline stages" value={completed} max={steps.length}/>
        <ol className="pipeline-stages">
          {steps.map(step => <li key={step.id ?? step.step_name}>
            <span>{stageNames[step.step_name] ?? step.step_name}</span>
            <PipelineStatus status={step.status}/>
          </li>)}
        </ol>
      </>}
    </section>
  </>;
}
