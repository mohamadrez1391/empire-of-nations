// NationCraft Map module — unified StrategyMap system.
//
// One MapLibre instance renders both the 2D grand-strategy view and the
// interactive 3D globe (Mapterhorn terrain). All game geometry is built
// from the API payload, keyed by database province / country ids — no
// name-join, no Natural Earth dependency for the interactive layer.
export { default as StrategyMap } from './core/StrategyMap'
export { default as Attribution } from './core/Attribution'
export * from './core/mapConfig'
export * from './core/gameGeoJSON'
export * from './core/projectionController'
export * from './layers/gameState'
export * from './layers/strategicLayers'
export { default as MapModeBar } from './overlays/MapModeBar'
export { default as EconomyOverlay } from './overlays/EconomyOverlay'
export { default as MilitaryOverlay } from './overlays/MilitaryOverlay'
export { default as LogisticsOverlay } from './overlays/LogisticsOverlay'
export { default as IntelligenceOverlay } from './overlays/IntelligenceOverlay'
export { default as AttackPlanner } from './overlays/AttackPlanner'
export { default as MapOverlay } from './overlays/MapOverlay'
export { default as DiplomaticChamber } from './diplomacy/DiplomaticChamber'
