import { useEffect, useState } from 'react';
import HomeTab from './components/HomeTab';
import TPATab from './components/TPATab';
import FertsTab from './components/FertsTab';
import ConfigTab from './components/ConfigTab';
import LogsTab from './components/LogsTab';
import { I18nProvider, useT } from './i18n';
import { api, setNetErrorMsg } from './api';
import { useConfirm } from './Confirm';
import LevelBadge, { SensorIcon, StateIcon } from './LevelBadge';

declare const __APP_VERSION__: string;

export type AQStatus = {
  wifiConnected: boolean;
  wifiSsid?: string;
  wifiRssi?: number;
  wifiIp?: string;
  apActive?: boolean;
  apSsid?: string;
  time: string;
  rtcConnected?: boolean;
  rtcLostPower?: boolean;
  waterLevel: number;
  float: boolean;
  emergency: boolean;
  maintenance: boolean;
  tpaState: string;
  canister: boolean;
  tpaInterval: number;
  tpaAutoEnabled: boolean;
  tpaHour: number;
  tpaMinute: number;
  tpaLastRun: number;
  tpaPercent: number;
  tpaConfigReady: boolean;
  tpaPlannedLiters?: number;
  tpaBlockedReason?: string;
  lastError?: string;
  tpaErrorStage?: string;
  tpaErrorLevelCm?: number;
  tpaErrorLevelPct?: number;
  tpaErrorShortL?: number;
  sensorsOk?: boolean;
  ultrasonicMinMm?: number;
  primeML: number;
  primeEnabled: boolean;
  reservoirMechFloat?: boolean;
  reservoirFillTimeoutMin?: number;
  aqHeight: number;
  aqMarginMm: number;
  aqLength: number;
  aqWidth: number;
  sensorFullDistanceMm: number;
  aquariumVolume: number;
  litersPerCm: number;
  canisterSafePct: number;
  /** Minutes the feeding pause keeps the canister off. */
  feedPauseMin?: number;
  /** Seconds left in the running feeding pause, 0 when none. */
  feedingLeft?: number;
  drainFlowRate: number;
  refillFlowRate: number;
  drainNominalLPH: number;
  refillNominalLPH: number;
  primeRatio: number;
  reservoirVolume: number;
  reservoirSafetyML: number;
  pumpGoalLiters?: number;
  pumpProgressLiters?: number;
  pumpElapsedMs?: number;
  language: number;
  firmwareVersion?: string;
  resetReason?: string;
  uptimeMs?: number;
  stocks: {
    name: string;
    stock: number;
    /** Full-bottle volume in mL. Absent on firmware older than the setting. */
    cap?: number;
    doses: number[];
    sH: number[];
    sM: number[];
    fR: number;
    pwm: number;
    en?: boolean;
  }[];
};

/** The firmware sends "YYYY/MM/DD HH:MM:SS"; the header only needs HH:MM. */
const clockOf = (t?: string) => {
  if (!t) return '--:--';
  const m = t.match(/(\d{2}):(\d{2})/);
  return m ? `${m[1]}:${m[2]}` : t;
};

const Ico = ({ d }: { d: string }) => (
  <svg viewBox="0 0 24 24" className="h-[22px] w-[22px]" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d={d} />
  </svg>
);

const TABS = [
  { id: 'home', icon: <Ico d="M3 11.5 12 4l9 7.5M5.5 10v9.5h4.5v-5h4v5h4.5V10" />, key: 'nav.home' },
  { id: 'tpa', icon: <Ico d="M12 3.5s6 6.2 6 10.5a6 6 0 0 1-12 0c0-4.3 6-10.5 6-10.5Z" />, key: 'nav.tpa' },
  { id: 'ferts', icon: <Ico d="M9.5 3.5h5M10.5 3.5v6L5.6 18a2 2 0 0 0 1.8 3h9.2a2 2 0 0 0 1.8-3l-4.9-8.5v-6M8 15h8" />, key: 'nav.ferts' },
  { id: 'logs', icon: <Ico d="M8 4.5h8a2 2 0 0 1 2 2v13l-3-1.8-3 1.8-3-1.8-3 1.8v-13a2 2 0 0 1 2-2ZM9 9h6M9 12.5h4" />, key: 'nav.logs' },
  { id: 'config', icon: <Ico d="M4 7h10M18 7h2M4 17h2M10 17h10M14 7a2 2 0 1 0 4 0 2 2 0 0 0-4 0ZM6 17a2 2 0 1 0 4 0 2 2 0 0 0-4 0Z" />, key: 'nav.config' },
] as const;

function AppContent() {
  const { t } = useT();
  const { ask, dialog } = useConfirm();
  const [legend, setLegend] = useState(false);
  const [tab, setTab] = useState<'home' | 'tpa' | 'ferts' | 'logs' | 'config'>('home');
  const [status, setStatus] = useState<AQStatus | null>(null);
  const [wifiDot, setWifiDot] = useState(false);
  // Stamped into the LittleFS image at buildfs time, so it names the commit the
  // bundled assets actually belong to. __APP_VERSION__ is the dev-server value
  // and only shows when the file is absent.
  const [uiVersion, setUiVersion] = useState(__APP_VERSION__);

  useEffect(() => {
    setNetErrorMsg(t('net.error'));
  }, [t]);

  useEffect(() => {
    // Initial fetch
    fetch('/api/status')
      .then((r) => r.json())
      .then((data) => {
        setStatus(data);
        setWifiDot(true);
        if (data.wifiConnected !== undefined) {
          document.body.className = data.wifiConnected ? '' : 'ap-mode';
          if (!data.wifiConnected) setTab('config');
        }
      })
      .catch(() => setWifiDot(false));

    // Absent on the dev server and on any image built before this existed;
    // the compile-time fallback already in state covers both.
    fetch('/version.json')
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => { if (d?.ui) setUiVersion(d.ui); })
      .catch(() => { /* keep the fallback */ });

    // SSE Real-time Updates.
    //
    // EventSource retries a transient drop by itself, but once it reaches
    // CLOSED — the firmware rebooting, an OTA, a non-200 — it stays closed for
    // good. The page then sits there showing the last values it happened to
    // receive, indistinguishable from live ones. Reopen it instead.
    let evtSource: EventSource | null = null;
    let retry: ReturnType<typeof setTimeout> | null = null;
    let stopped = false;

    const connect = () => {
      if (stopped) return;
      evtSource = new EventSource('/events');

      evtSource.addEventListener('status', (e) => {
        try {
          const d = JSON.parse((e as MessageEvent).data);
          setStatus(d);
          setWifiDot(true);
          if (d.wifiConnected !== undefined) {
            document.body.className = d.wifiConnected ? '' : 'ap-mode';
          }
        } catch (err) {
          console.error(err);
        }
      });

      evtSource.onerror = () => {
        setWifiDot(false);
        if (evtSource?.readyState === EventSource.CLOSED) {
          evtSource.close();
          evtSource = null;
          if (!stopped && retry === null) {
            retry = setTimeout(() => {
              retry = null;
              connect();
            }, 3000);
          }
        }
      };
    };

    connect();

    return () => {
      stopped = true;
      if (retry !== null) clearTimeout(retry);
      evtSource?.close();
    };
  }, []);

  return (
    <div className="min-h-screen pb-nav">
      {/* Outside the header: its backdrop-blur would trap a fixed overlay. */}
      {dialog}
      {/* Header */}
      <header className="sticky top-0 z-20 border-b border-white/[0.06] bg-bg/70 backdrop-blur-xl">
        <div className="mx-auto flex w-full max-w-[640px] items-center gap-2.5 px-4 py-2.5 lg:max-w-[1100px]">
          <span
            className={`h-2.5 w-2.5 flex-none rounded-full ${wifiDot ? 'bg-accent2 shadow-[0_0_8px_var(--accent2)]' : 'bg-danger shadow-[0_0_8px_var(--danger)]'
              }`}
            title={wifiDot ? 'online' : 'offline'}
          />
          <div className="min-w-0 flex-1">
            <h1 className="truncate bg-gradient-to-r from-accent2 to-accent bg-clip-text text-[17px] font-bold leading-tight tracking-[0.28em] text-transparent">IARA</h1>
          </div>

          {/* State at a glance, on every tab: lit when active, dimmed when not.
              A title tooltip never shows on a phone, so a tap spells them out. */}
          <button
            onClick={() => setLegend(v => !v)}
            aria-expanded={legend}
            aria-label={t('header.legend')}
            className="flex flex-none items-center gap-1.5 rounded-lg px-1 py-1 active:bg-white/10"
          >
            <StateIcon icon="🌀" on={status?.canister} label={t('home.canister')} />
            <StateIcon icon="🛟" on={status?.float} label={t('home.float')} />
            <StateIcon icon="🔧" on={status?.maintenance} label={t('home.maintenance')} />
            <SensorIcon
              ok={status?.sensorsOk}
              okLabel={t('home.sensorOk')}
              downLabel={t('home.sensorDown')}
            />
          </button>

          {/* The level matters from every tab — except Home, whose first card
              already shows it in large type. */}
          {tab !== 'home' && <LevelBadge status={status} />}

          <span className="flex-none font-mono text-xs tabular-nums text-muted">
            {clockOf(status?.time)}
          </span>

          {/* Reachable from every tab: at the bottom of Config it was the last
              thing found by someone in a hurry. */}
          {!status?.emergency && (
            <button
              onClick={async () => {
                if (await ask(t('confirm.emergency'))) api('POST', '/api/emergency/stop');
              }}
              aria-label={t('config.emergencyStop')}
              title={t('config.emergencyStop')}
              className="flex h-9 w-9 flex-none items-center justify-center rounded-full border border-danger/50 bg-danger/15 text-base active:scale-90"
            >
              🛑
            </button>
          )}
        </div>

        {legend && (
          <div className="mx-auto grid w-full max-w-[640px] grid-cols-2 gap-x-3 gap-y-1 px-4 pb-2.5 text-[11px] lg:max-w-[1100px]">
            {[
              { icon: '🌀', label: t('home.canister'), on: status?.canister },
              { icon: '🛟', label: t('home.float'), on: status?.float },
              { icon: '🔧', label: t('home.maintenance'), on: status?.maintenance },
              { icon: status?.sensorsOk === false ? '⚠️' : '📡', label: t('header.sensor'), on: status?.sensorsOk !== false },
            ].map((x) => (
              <span key={x.label} className="flex items-center gap-1.5">
                <span>{x.icon}</span>
                <span className="min-w-0 truncate text-muted">{x.label}</span>
                <span className={`ml-auto font-bold ${x.on ? 'text-accent2' : 'text-muted/60'}`}>
                  {x.on ? t('header.on') : t('header.off')}
                </span>
              </span>
            ))}
          </div>
        )}
      </header>

      {/* Global alerts — visible from every tab */}
      {!wifiDot && (
        <div className="mx-auto w-full max-w-[640px] px-4 pt-3 lg:max-w-[1100px]">
          <div className="note bg-danger/15 text-danger">{t('net.stale')}</div>
        </div>
      )}

      {(status?.emergency || status?.maintenance) && (
        <div className="mx-auto flex w-full max-w-[640px] flex-col gap-2 px-3 pt-3 lg:max-w-[1100px]">
          {status?.emergency && (
            <div className="note note-d flex flex-col items-center gap-2 text-center text-sm font-bold text-danger">
              <span className="animate-pulse">{t('emergency.banner')}</span>
              <button
                onClick={async () => {
                  if (await ask(t('confirm.emergencyClear'))) api('POST', '/api/emergency/stop');
                }}
                className="btn btn-g btn-xs"
              >
                {t('config.emergencyClear')}
              </button>
            </div>
          )}
          {status?.maintenance && (
            <div className="note note-w text-center text-sm font-bold text-warn">
              {t('maintenance.banner')}
            </div>
          )}
        </div>
      )}

      {/* Tab content — single column, phone first */}
      <main className="mx-auto w-full max-w-[640px] p-3 lg:max-w-[1100px]">
        {tab === 'home' && <HomeTab status={status} />}
        {tab === 'tpa' && <TPATab status={status} />}
        {tab === 'ferts' && <FertsTab status={status} />}
        {tab === 'logs' && <LogsTab rtcConnected={status?.rtcConnected} rtcLostPower={status?.rtcLostPower} />}
        {tab === 'config' && <ConfigTab status={status} uiVersion={uiVersion} />}
      </main>

      {/* Bottom Navigation: floating glass pill */}
      <nav className="tabs fixed inset-x-0 bottom-0 z-30 px-3 pb-[calc(var(--safe-b)+10px)]">
        <div className="mx-auto flex w-full max-w-[480px] justify-around rounded-full border border-white/10 bg-card/80 p-1.5 shadow-[0_14px_40px_-10px_rgba(0,0,0,0.8)] backdrop-blur-xl">
          {TABS.map((tb) => {
            const active = tab === tb.id;
            return (
              <button
                key={tb.id}
                onClick={() => setTab(tb.id)}
                aria-current={active ? 'page' : undefined}
                className={`flex min-h-[48px] flex-1 flex-col items-center justify-center gap-0.5 rounded-full transition-all active:scale-95 ${active ? 'bg-accent2/15 text-accent2' : 'text-muted hover:text-text'
                  }`}
              >
                {tb.icon}
                <span className="text-[10px] font-semibold leading-none tracking-wide">{t(tb.key)}</span>
              </button>
            );
          })}
        </div>
      </nav>
    </div>
  );
}

function App() {
  const [initialLang, setInitialLang] = useState<number | undefined>(undefined);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    fetch('/api/status')
      .then((r) => r.json())
      .then((d) => {
        setInitialLang(d.language ?? 0);
        setReady(true);
      })
      .catch(() => {
        setInitialLang(0);
        setReady(true);
      });
  }, []);

  if (!ready) return null;

  return (
    <I18nProvider initialLang={initialLang}>
      <AppContent />
    </I18nProvider>
  );
}

export default App;
