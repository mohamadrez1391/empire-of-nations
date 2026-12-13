/**
 * Map overlay panels.
 *
 * These replace the old separate Economy / Military / Infrastructure /
 * Logistics / Intelligence pages: the map stays on screen and each domain
 * opens a panel on top of it. Every control here calls a real Django
 * endpoint and re-reads the affected data afterwards, so what the panel
 * shows is what the server actually stored.
 *
 * A control is disabled (with the reason shown) when the backend has not
 * implemented it, rather than being wired to a no-op.
 */
import { useState, useEffect, useCallback } from 'react'
import { api } from '../../api/client'
import { fmtCompact, fmtMoney } from '../../utils/format'

const C = {
    panel: 'rgba(6, 20, 33, 0.94)',
    line: 'rgba(63,122,158,0.3)',
    lineSoft: 'rgba(63,122,158,0.14)',
    text: '#E6F0F7',
    text2: '#A9C2D4',
    text3: '#6C879B',
    gold: '#F4C95D',
    cyan: '#22D3EE',
    green: '#35D07F',
    red: '#FF5364',
    amber: '#FFB547',
    violet: '#A78BFA',
}

const s = {
    overlay: {
        position: 'absolute', inset: 0, zIndex: 200,
        background: 'rgba(2, 8, 14, 0.55)',
        backdropFilter: 'blur(3px)',
        display: 'flex', justifyContent: 'center', alignItems: 'flex-start',
        padding: '56px 20px 20px', overflowY: 'auto',
    },
    panel: {
        background: C.panel, border: `1px solid ${C.line}`, borderRadius: 14,
        width: 'min(1080px, 100%)', boxShadow: '0 24px 60px rgba(0,0,0,.6)',
    },
    head: {
        display: 'flex', justifyContent: 'space-between', alignItems: 'center',
        padding: '14px 20px', borderBottom: `1px solid ${C.lineSoft}`,
    },
    title: { fontFamily: "'Cinzel',serif", fontSize: 15, letterSpacing: '.16em', color: C.gold },
    close: {
        background: 'transparent', border: `1px solid ${C.line}`, color: C.text2,
        borderRadius: 7, width: 32, height: 32, cursor: 'pointer', fontSize: 15,
    },
    body: { padding: '18px 20px 22px' },
    cols: { display: 'grid', gap: 16, gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))' },
    card: { background: 'rgba(4,18,30,.55)', border: `1px solid ${C.lineSoft}`, borderRadius: 10, padding: '14px 16px' },
    cardTitle: { fontFamily: "'Cinzel',serif", fontSize: 10, letterSpacing: '.18em', color: C.gold, margin: '0 0 10px' },
    row: { display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 10, padding: '7px 0', borderBottom: `1px solid ${C.lineSoft}` },
    label: { fontSize: 12, color: C.text2 },
    value: { fontFamily: "'Orbitron',sans-serif", fontSize: 12, color: C.text },
    btn: {
        fontFamily: "'Cinzel',serif", fontSize: 10, letterSpacing: '.1em', padding: '8px 14px',
        borderRadius: 7, border: `1px solid ${C.line}`, background: 'rgba(31,88,112,.25)',
        color: C.text, cursor: 'pointer', whiteSpace: 'nowrap',
    },
    btnPrimary: { background: `linear-gradient(135deg, ${C.gold}, #E0AE3C)`, color: '#16202B', borderColor: C.gold, fontWeight: 700 },
    btnDanger: { background: 'rgba(255,83,100,.18)', borderColor: 'rgba(255,83,100,.45)', color: '#FFC9CF' },
    disabled: { opacity: 0.45, cursor: 'not-allowed' },
    note: { fontSize: 11, color: C.text3, fontStyle: 'italic', marginTop: 8 },
    error: {
        background: 'rgba(255,83,100,.14)', border: '1px solid rgba(255,83,100,.4)',
        color: '#FFC9CF', padding: '9px 13px', borderRadius: 7, fontSize: 12, marginBottom: 12,
    },
    ok: {
        background: 'rgba(53,208,127,.14)', border: '1px solid rgba(53,208,127,.4)',
        color: '#B7F0D0', padding: '9px 13px', borderRadius: 7, fontSize: 12, marginBottom: 12,
    },
    empty: { fontSize: 11, color: C.text3, fontStyle: 'italic', padding: '10px 0' },
    pill: { fontSize: 9, padding: '2px 7px', borderRadius: 4, border: `1px solid ${C.lineSoft}`, color: C.text2 },
}

function Row({ label, value, action }) {
    return (
        <div style={s.row}>
            <span style={s.label}>{label}</span>
            <span style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <span style={s.value}>{value}</span>
                {action}
            </span>
        </div>
    )
}

function Card({ title, children, action }) {
    return (
        <div style={s.card} data-ov-card={title}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <h4 style={s.cardTitle}>{title}</h4>
                {action}
            </div>
            {children}
        </div>
    )
}

/* ══════════════════════════════════════════════════════════════════════════ */

export default function MapOverlay({ domain, country, strategy, isFa, onClose, onChanged }) {
    const [data, setData] = useState({})
    const [busy, setBusy] = useState(null)
    const [error, setError] = useState(null)
    const [ok, setOk] = useState(null)
    const [catalog, setCatalog] = useState([])
    const [ownProvinces, setOwnProvinces] = useState([])

    const t = useCallback((en, fa) => (isFa ? fa : en), [isFa])

    const reload = useCallback(async () => {
        if (!country?.id) return
        try {
            switch (domain) {
                case 'economy': {
                    const [plants, mines, factories, infra] = await Promise.all([
                        api.getCountryPowerPlants(country.id).catch(() => []),
                        api.getCountryMines(country.id).catch(() => []),
                        api.getCountryDefenseFactories(country.id).catch(() => []),
                        api.getCountryInfra(country.id).catch(() => []),
                    ])
                    setData({
                        power_plants: plants?.items || plants || [],
                        mines: mines?.items || mines || [],
                        factories: factories?.items || factories || [],
                        infra: infra?.items || infra || [],
                    })
                    break
                }
                case 'military': {
                    const [forces, units, inventory, shop, commanders, provinces] = await Promise.all([
                        api.getCountryForces(country.id).catch(() => []),
                        api.getCountryUnits(country.id).catch(() => []),
                        api.getCountryInventory(country.id).catch(() => []),
                        api.getShop(country.id).catch(() => []),
                        api.getCommanders(country.id).catch(() => []),
                        api.getCountryProvinces(country.id).catch(() => []),
                    ])
                    setData({
                        forces: forces?.items || forces || [],
                        units: units?.items || units || [],
                        inventory: inventory?.items || inventory || [],
                        shop: shop?.items || shop || [],
                        commanders: commanders?.items || commanders || [],
                    })
                    setOwnProvinces(provinces?.items || provinces || [])
                    break
                }
                case 'infrastructure': {
                    const [cat, built] = await Promise.all([
                        api.getInfraCatalog().catch(() => []),
                        api.getCountryInfra(country.id).catch(() => []),
                    ])
                    setCatalog(cat?.items || cat || [])
                    setData({ built: built?.items || built || [] })
                    break
                }
                case 'logistics': {
                    const [routes, moves, summary] = await Promise.all([
                        api.getCountryTradeRoutes(country.id).catch(() => []),
                        api.getCountryMovements(country.id).catch(() => []),
                        strategy || null,
                    ])
                    setData({
                        routes: routes?.items || routes || [],
                        movements: moves?.items || moves || [],
                    })
                    break
                }
                case 'intelligence': {
                    const [spy, wars] = await Promise.all([
                        api.getSpyOperations(country.id).catch(() => null),
                        api.getWarOverview(country.id).catch(() => null),
                    ])
                    setData({ spy, wars })
                    break
                }
                default:
                    setData({})
            }
            setError(null)
        } catch (err) {
            setError(err.message || 'Failed to load')
        }
    }, [domain, country?.id, strategy])

    useEffect(() => { setOk(null); reload() }, [reload])

    /** Run a mutating call, then re-read so the panel shows stored truth. */
    async function act(key, fn, successMessage) {
        setBusy(key)
        setError(null)
        setOk(null)
        try {
            await fn()
            setOk(successMessage)
            await reload()
            onChanged?.()
        } catch (err) {
            setError(err.message || 'Action failed')
        } finally {
            setBusy(null)
        }
    }

    if (!country) return null

    const btn = (key, label, fn, msg, variant) => (
        <button
            style={{ ...s.btn, ...(variant ? { [variant]: true } : {}), ...(busy === key ? s.disabled : {}) }}
            data-ov-action={key}
            disabled={busy === key}
            onClick={() => act(key, fn, msg)}
        >
            {busy === key ? '…' : label}
        </button>
    )

    const title = {
        economy: t('ECONOMY', 'اقتصاد'),
        military: t('MILITARY', 'نظامی'),
        infrastructure: t('INFRASTRUCTURE', 'زیرساخت'),
        logistics: t('LOGISTICS', 'لجستیک'),
        intelligence: t('INTELLIGENCE', 'اطلاعات'),
    }[domain]

    return (
        <div style={s.overlay} data-ov-open={domain} onClick={e => e.target === e.currentTarget && onClose()}>
            <div style={s.panel}>
                <div style={s.head}>
                    <div style={s.title}>{title} — {country.name}</div>
                    <button style={s.close} onClick={onClose}>✕</button>
                </div>
                <div style={s.body}>
                    {error && <div style={s.error}>{error}</div>}
                    {ok && <div style={s.ok}>{ok}</div>}

                    {domain === 'economy' && (
                        <div style={s.cols}>
                            <Card
                                title={t('POWER', 'نیروگاه')}
                                action={btn('pp', t('BUILD', 'بساز'), () =>
                                    api.createPowerPlant(country.id, { plant_type: 'coal', name: 'Plant' }),
                                    t('Power plant built.', 'نیروگاه ساخته شد.'))}
                            >
                                {data.power_plants?.length ? data.power_plants.map(p => (
                                    <Row key={p.id} label={`${p.plant_type} L${p.level}`}
                                        value={`${fmtCompact(p.energy_output)} E`} />
                                )) : <div style={s.empty}>{t('None built.', 'ساخته نشده.')}</div>}
                            </Card>

                            <Card
                                title={t('MINES', 'معادن')}
                                action={btn('mn', t('BUILD', 'بساز'), () =>
                                    api.createMine(country.id, { resource_type: 'iron', name: 'Mine' }),
                                    t('Mine built.', 'معدن ساخته شد.'))}
                            >
                                {data.mines?.length ? data.mines.map(m => (
                                    <Row key={m.id} label={`${m.resource_type} L${m.level}`}
                                        value={fmtCompact(m.daily_output)}
                                        action={btn(`mu${m.id}`, '▲', () =>
                                            api.upgradeMine(country.id, m.id), t('Upgraded.', 'ارتقا یافت.'))} />
                                )) : <div style={s.empty}>{t('None built.', 'ساخته نشده.')}</div>}
                            </Card>

                            <Card
                                title={t('DEFENCE INDUSTRY', 'صنایع دفاعی')}
                                action={btn('df', t('BUILD', 'بساز'), () =>
                                    api.createDefenseFactory(country.id, { product_type: 'tanks', name: 'Factory' }),
                                    t('Factory built.', 'کارخانه ساخته شد.'))}
                            >
                                {data.factories?.length ? data.factories.map(f => (
                                    <Row key={f.id} label={`${f.product_type} L${f.level}`}
                                        value={fmtCompact(f.production_rate)}
                                        action={btn(`fu${f.id}`, '▲', () =>
                                            api.upgradeDefenseFactory(country.id, f.id), t('Upgraded.', 'ارتقا یافت.'))} />
                                )) : <div style={s.empty}>{t('None built.', 'ساخته نشده.')}</div>}
                            </Card>

                            <Card title={t('TAXATION', 'مالیات')}>
                                <Row
                                    label={t('Current rate', 'نرخ فعلی')}
                                    value={`${country.tax_rate}%`}
                                    action={btn('tax', t('SET 20%', 'تنظیم ۲۰٪'), () =>
                                        api.setTax(country.id, 20), t('Tax rate updated.', 'نرخ مالیات تغییر کرد.'))}
                                />
                                <div style={s.note}>
                                    {t('Affects income and public approval each turn.',
                                       'بر درآمد و محبوبیت هر نوبت اثر دارد.')}
                                </div>
                            </Card>
                        </div>
                    )}

                    {domain === 'infrastructure' && (
                        <>
                            <div style={s.note}>
                                {t('Every 10% of income collected moves a nation toward its next income tier. Each level costs more.',
                                   'هر ۱۰٪ درآمد جمع‌آوری‌شده یک کشور را به رده درآمدی بعدی می‌برد. هر سطح گران‌تر است.')}
                            </div>
                            <div style={{ ...s.cols, marginTop: 12 }}>
                                {catalog.map(item => {
                                    const built = (data.built || []).find(b => b.infra_type === item.id)
                                    return (
                                        <div key={item.id} style={s.card}>
                                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                                <b style={{ fontSize: 13, color: C.text }}>
                                                    {item.icon} {item.name}
                                                </b>
                                                {built && <span style={s.pill}>LV {built.level}</span>}
                                            </div>
                                            <div style={{ fontSize: 11, color: C.text3, margin: '5px 0 9px' }}>
                                                {item.description}
                                            </div>
                                            <Row
                                                label={t('Cost', 'هزینه')}
                                                value={fmtMoney(item.cost)}
                                                action={btn(`ib_${item.id}`,
                                                    built ? t('UPGRADE', 'ارتقا') : t('BUILD', 'بساز'),
                                                    () => built
                                                        ? api.upgradeInfra(country.id, built.id)
                                                        : api.buildInfra(country.id, item.id),
                                                    built ? t('Upgraded.', 'ارتقا یافت.') : t('Built.', 'ساخته شد.'))}
                                            />
                                        </div>
                                    )
                                })}
                                {catalog.length === 0 && (
                                    <div style={s.empty}>{t('No catalogue available.', 'کاتالوگ در دسترس نیست.')}</div>
                                )}
                            </div>
                        </>
                    )}

                    {domain === 'military' && (
                        <div style={s.cols}>
                            <Card title={t('GARRISONS', 'پادگان‌ها')}>
                                {data.forces?.length ? data.forces.map(f => (
                                    <Row key={`${f.province_id}_${f.unit_type}`}
                                        label={`${f.unit_type} · ${f.province_name || `#${f.province_id}`}`}
                                        value={fmtCompact(f.quantity)} />
                                )) : <div style={s.empty}>{t('No troops stationed.', 'نیرویی مستقر نیست.')}</div>}
                            </Card>

                            <Card
                                title={t('DEPLOY TO PROVINCE', 'اعزام به استان')}
                                action={data.ownProvinces?.length ? (
                                    <select
                                        id="nc-deploy-prov"
                                        style={{ background: 'rgba(4,18,30,.9)', color: C.text, border: `1px solid ${C.line}`, borderRadius: 6, padding: '4px 8px', fontSize: 11 }}
                                    >
                                        {data.ownProvinces.map(p => (
                                            <option key={p.id} value={p.id}>{p.name}</option>
                                        ))}
                                    </select>
                                ) : null}
                            >
                                <Row
                                    label={t('Unit type', 'نوع یگان')}
                                    value={
                                        <select
                                            id="nc-deploy-unit"
                                            style={{ background: 'rgba(4,18,30,.9)', color: C.text, border: `1px solid ${C.line}`, borderRadius: 6, padding: '4px 8px', fontSize: 11 }}
                                        >
                                            {['infantry', 'armor', 'artillery', 'fighter', 'naval'].map(u => (
                                                <option key={u} value={u}>{u}</option>
                                            ))}
                                        </select>
                                    }
                                />
                                <Row
                                    label={t('Quantity', 'تعداد')}
                                    value={
                                        <input
                                            id="nc-deploy-qty"
                                            type="number"
                                            min="1"
                                            defaultValue="100"
                                            style={{ width: 80, background: 'rgba(4,18,30,.9)', color: C.text, border: `1px solid ${C.line}`, borderRadius: 6, padding: '4px 8px', fontSize: 11 }}
                                        />
                                    }
                                    action={btn('dep', t('DEPLOY', 'اعزام'), () => {
                                        const pid = document.getElementById('nc-deploy-prov')?.value
                                        const unit = document.getElementById('nc-deploy-unit')?.value
                                        const qty = Number(document.getElementById('nc-deploy-qty')?.value || 0)
                                        if (!pid) throw new Error('Select a province')
                                        return api.deployUnits(country.id, pid, unit, qty)
                                    }, t('Deployed.', 'اعزام شد.'))}
                                />
                            </Card>

                            <Card
                                title={t('EQUIPMENT SHOP', 'فروشگاه تجهیزات')}
                            >
                                {data.shop?.length ? data.shop.slice(0, 10).map(e => (
                                    <Row key={e.id} label={`${e.name}${e.owned ? ` (${e.owned})` : ''}`}
                                        value={fmtMoney(e.price)}
                                        action={btn(`buy${e.id}`, t('BUY', 'خرید'), () =>
                                            api.buyEquipment(country.id, e.id), t('Purchased.', 'خریداری شد.'))} />
                                )) : (
                                    <div style={s.empty}>
                                        {t('The equipment catalogue is empty — no items are seeded yet.',
                                           'کاتالوگ تجهیزات خالی است — هنوز موردی ثبت نشده.')}
                                    </div>
                                )}
                            </Card>

                            <Card
                                title={t('COMMANDERS', 'فرماندهان')}
                                action={btn('cmd', t('COMMISSION', 'انتصاب'), () =>
                                    api.createCommander(country.id, { name: `Officer ${Date.now() % 1000}`, specialization: 'ground' }),
                                    t('Commander commissioned.', 'فرمانده منصوب شد.'))}
                            >
                                {data.commanders?.length ? data.commanders.map(c => (
                                    <Row key={c.id} label={`${c.name} (${c.specialization})`}
                                        value={`LV${c.level} ×${c.attack_bonus.toFixed(2)}`} />
                                )) : <div style={s.empty}>{t('None commissioned.', 'منصوب نشده.')}</div>}
                            </Card>
                        </div>
                    )}

                    {domain === 'logistics' && (
                        <div style={s.cols}>
                            <Card title={t('ARMY MOVEMENTS', 'جابه‌جایی ارتش')}>
                                {data.movements?.length ? data.movements.map(m => (
                                    <Row key={m.id}
                                        label={`${m.unit_type} ×${m.quantity} → ${m.to_province_id}`}
                                        value={`${t('ETA', 'تخمین')} ${m.eta_turn}`} />
                                )) : <div style={s.empty}>{t('No armies in transit.', 'ارتشی در حال جابه‌جایی نیست.')}</div>}
                            </Card>

                            <Card title={t('TRADE ROUTES', 'مسیرهای تجاری')}>
                                {data.routes?.length ? data.routes.map(r => (
                                    <Row key={r.id} label={`${r.resource_type} · ${r.destination_name || r.source_name}`}
                                        value={fmtCompact(r.quantity_per_turn)} />
                                )) : <div style={s.empty}>{t('No active routes.', 'مسیر فعالی نیست.')}</div>}
                            </Card>

                            <Card title={t('SUPPLY POSTURE', 'وضعیت پشتیبانی')}>
                                {strategy?.air_naval ? (
                                    <>
                                        <Row label={t('Air strength', 'توان هوایی')} value={fmtCompact(strategy.air_naval.air_strength)} />
                                        <Row label={t('Ground strength', 'توان زمینی')} value={fmtCompact(strategy.air_naval.ground_strength)} />
                                        <Row label={t('Naval strength', 'توان دریایی')} value={fmtCompact(strategy.air_naval.naval_strength)} />
                                        <Row label={t('Naval bases', 'پایگاه دریایی')} value={strategy.air_naval.naval_bases} />
                                        <Row label={t('Upkeep / turn', 'هزینه هر نوبت')} value={fmtMoney(strategy.construction?.totals?.upkeep_per_turn || 0)} />
                                    </>
                                ) : <div style={s.empty}>{t('No supply data.', 'داده پشتیبانی نیست.')}</div>}
                            </Card>
                        </div>
                    )}

                    {domain === 'intelligence' && (
                        <div style={s.cols}>
                            <Card title={t('WAR ROOM', 'اتاق جنگ')}>
                                {data.wars?.wars?.length ? data.wars.wars.map(w => (
                                    <Row key={w.war_id} label={`${w.enemy.name} (${w.status})`}
                                        value={`${w.active_battle_count} ${t('battles', 'نبرد')}`} />
                                )) : <div style={s.empty}>{t('Not at war.', 'در جنگ نیستید.')}</div>}
                            </Card>
                            <Card title={t('ESPIONAGE', 'جاسوسی')}>
                                <div style={s.note}>
                                    {t('Spy missions are not implemented on the server yet, so this panel does not offer controls it cannot honour.',
                                       'عملیات جاسوسی هنوز در سرور پیاده‌سازی نشده، بنابراین این پنل کنترلی که نتواند اجرا کند ارائه نمی‌دهد.')}
                                </div>
                            </Card>
                        </div>
                    )}
                </div>
            </div>
        </div>
    )
}
