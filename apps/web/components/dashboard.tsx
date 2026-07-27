"use client";

import { Activity, ArrowUpRight, Bell, Boxes, CircleGauge, Plus, Search, Settings2, ShieldCheck, Sparkles } from "lucide-react";
import { useMemo, useState } from "react";

import type { Provider } from "@/lib/providers";

const metrics = [
  { label: "Monthly commitments", value: "$1,842", note: "Across 10 services" },
  { label: "Usage-based spend", value: "$611", note: "+8.2% this period" },
  { label: "Estimated month total", value: "$2,706", note: "$253 above plan" },
  { label: "Services at risk", value: "3", note: "2 need attention today" },
];

const sampleMeters = [
  { name: "OpenAI", value: "$27.60", label: "remaining", usage: 72, runway: "8 days", tone: "risk" },
  { name: "Modal", value: "$109.00", label: "budget left", usage: 46, runway: "19 days", tone: "good" },
  { name: "Resend", value: "7,860", label: "emails left", usage: 84, runway: "5 days", tone: "risk" },
];

export function Dashboard({ providers }: { providers: Provider[] }) {
  const [query, setQuery] = useState("");
  const [selected, setSelected] = useState<Provider | null>(null);
  const filtered = useMemo(
    () => providers.filter((provider) => `${provider.name} ${provider.category}`.toLowerCase().includes(query.toLowerCase())),
    [providers, query],
  );

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a className="brand" href="#top" aria-label="Meterboard home">
          <span className="brand-mark"><CircleGauge size={18} /></span>
          <span>Meterboard</span>
        </a>
        <nav className="nav" aria-label="Primary navigation">
          <a className="nav-item active" href="#overview"><Activity size={16} />Overview</a>
          <a className="nav-item" href="#integrations"><Boxes size={16} />Applications<span className="nav-count">10</span></a>
          <a className="nav-item" href="#alerts"><Bell size={16} />Alerts<span className="alert-dot" /></a>
        </nav>
        <div className="sidebar-foot">
          <div className="truth-note"><ShieldCheck size={15} /><span>Credentials encrypted<br />Metrics keep their source</span></div>
          <button className="profile"><span className="avatar">P</span><span><strong>Personal</strong><small>Demo workspace</small></span><Settings2 size={15} /></button>
        </div>
      </aside>

      <main id="top" className="main">
        <header className="topbar">
          <div className="breadcrumb"><span>Personal</span><span>/</span><strong>Overview</strong></div>
          <div className="top-actions"><button className="icon-button" aria-label="Notifications"><Bell size={16} /></button><button className="primary" onClick={() => setSelected(providers[0])}><Plus size={15} />Connect app</button></div>
        </header>

        <section id="overview" className="content">
          <div className="hero-row">
            <div><p className="eyebrow"><Sparkles size={13} />ACCOUNT COMMAND CENTER</p><h1>Your software runway</h1><p className="lead">One precise view of what you pay, what remains, and what needs attention before it runs out.</p></div>
            <div className="sync-state"><span className="pulse" />Demo data · connector catalog is live</div>
          </div>

          <div className="metric-grid">
            {metrics.map((item) => <article className="metric-card" key={item.label}><span>{item.label}</span><strong>{item.value}</strong><small>{item.note}</small></article>)}
          </div>

          <div className="section-title"><div><h2>Runway watch</h2><p>Limits projected to matter this billing period.</p></div><button className="ghost">View all <ArrowUpRight size={14} /></button></div>
          <div className="runway-grid">
            {sampleMeters.map((meter) => (
              <article className="runway-card" key={meter.name}>
                <div className="runway-head"><span className={`service-dot ${meter.tone}`} /> <strong>{meter.name}</strong><span className={`status ${meter.tone}`}>{meter.tone === "risk" ? "At risk" : "Healthy"}</span></div>
                <div className="remaining"><strong>{meter.value}</strong><span>{meter.label}</span></div>
                <div className="bar"><span className={meter.tone} style={{ width: `${meter.usage}%` }} /></div>
                <div className="runway-foot"><span>{meter.usage}% used</span><span>{meter.runway} runway</span></div>
              </article>
            ))}
          </div>

          <section id="integrations" className="integrations">
            <div className="section-title"><div><h2>Connect your applications</h2><p>Choose an account. Meterboard asks only for the access that provider requires.</p></div><label className="search"><Search size={15} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search applications" aria-label="Search applications" /></label></div>
            <div className="provider-grid">
              {filtered.map((provider) => (
                <article className="provider-card" key={provider.slug}>
                  <div className="provider-icon" style={{ "--provider": provider.accent } as React.CSSProperties}>{provider.name.slice(0, 1)}</div>
                  <div className="provider-copy"><div><h3>{provider.name}</h3><span>{provider.category}</span></div><p>{provider.description}</p><small>{provider.connection} · {provider.access}</small></div>
                  <button className="connect" aria-label={`Connect ${provider.name}`} onClick={() => setSelected(provider)}>Connect</button>
                </article>
              ))}
            </div>
          </section>

          <div className="provenance-banner"><ShieldCheck size={19} /><div><strong>Truth stays attached to every number.</strong><p>Meterboard labels values as provider-reported, calculated, manual, or invoice-derived—and never invents a balance the provider does not expose.</p></div></div>
        </section>
      </main>

      {selected && <ConnectDialog provider={selected} close={() => setSelected(null)} />}
    </div>
  );
}

function ConnectDialog({ provider, close }: { provider: Provider; close: () => void }) {
  return <div className="modal-backdrop" role="presentation" onMouseDown={close}><section className="dialog" role="dialog" aria-modal="true" aria-labelledby="connect-title" onMouseDown={(event) => event.stopPropagation()}><div className="dialog-icon" style={{ "--provider": provider.accent } as React.CSSProperties}>{provider.name[0]}</div><p className="eyebrow">CONNECT APPLICATION</p><h2 id="connect-title">Connect {provider.name}</h2><p>{provider.description}. You need <strong>{provider.access.toLowerCase()}</strong> access.</p><div className="permission"><ShieldCheck size={17} /><span><strong>{provider.connection}</strong><small>Credential material is encrypted and never displayed again.</small></span></div><div className="dialog-actions"><button className="ghost" onClick={close}>Cancel</button><a className="primary" href={provider.setupUrl} target="_blank" rel="noreferrer">Open provider setup <ArrowUpRight size={14} /></a></div></section></div>;
}
