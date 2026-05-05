// Pipeline stages in order
export const PIPELINE_STAGES = [
  { key: 'intake',      label: 'Intake',    emoji: '💡', color: 'var(--blue)' },
  { key: 'validating',  label: 'Validate',  emoji: '🔍', color: 'var(--cyan)' },
  { key: 'designing',   label: 'Design',    emoji: '🎨', color: 'var(--purple)' },
  { key: 'planning',    label: 'Plan',      emoji: '🔧', color: 'var(--orange)' },
  { key: 'building',    label: 'Build',     emoji: '🔨', color: 'var(--yellow)' },
  { key: 'reviewing',   label: 'QA',        emoji: '🧪', color: 'var(--blue)' },
  { key: 'deploying',   label: 'Deploy',    emoji: '🚀', color: 'var(--green)' },
];

// Map every possible status to a display stage
export const STATUS_STAGE_MAP = {
  idea: 0,
  intake: 0,
  validating: 1,
  validated: 1,
  validation_review: 1,
  rejected: -1,
  designing: 2,
  design_review: 2,
  design_iterating: 2,
  design_approved: 2,
  planning: 3,
  plan_review: 3,
  building: 4,
  reviewing: 5,
  qa: 5,
  approval: 5,
  provisioning: 6,
  deploying: 6,
  live: 7,
  paused: -2,
  archived: -3,
  error: -4,
};

export const STATUS_BADGE_MAP = {
  idea:            { label: 'Idea',      variant: 'blue' },
  intake:          { label: 'Intake',    variant: 'blue' },
  validating:      { label: 'Validating', variant: 'cyan' },
  validated:       { label: 'Validated', variant: 'green' },
  validation_review: { label: 'Review', variant: 'yellow' },
  rejected:        { label: 'Rejected',  variant: 'red' },
  designing:       { label: 'Designing', variant: 'purple' },
  design_review:   { label: 'Design Review', variant: 'yellow' },
  design_iterating:{ label: 'Iterating', variant: 'purple' },
  design_approved: { label: 'Approved',  variant: 'green' },
  planning:        { label: 'Planning',  variant: 'orange' },
  plan_review:     { label: 'Plan Review', variant: 'yellow' },
  building:        { label: 'Building',  variant: 'yellow' },
  reviewing:       { label: 'QA',        variant: 'blue' },
  qa:              { label: 'QA',        variant: 'blue' },
  approval:        { label: 'Approval',  variant: 'yellow' },
  provisioning:    { label: 'Provisioning', variant: 'orange' },
  deploying:       { label: 'Deploying', variant: 'green' },
  live:            { label: 'Live',      variant: 'green' },
  paused:          { label: 'Paused',    variant: 'muted' },
  archived:        { label: 'Archived',  variant: 'muted' },
  error:           { label: 'Error',     variant: 'red' },
};

// Kanban columns for the dashboard
export const KANBAN_COLUMNS = [
  { key: 'intake',    title: 'Intake',     statuses: ['idea', 'intake'] },
  { key: 'validate',  title: 'Validation', statuses: ['validating', 'validated', 'validation_review'] },
  { key: 'design',    title: 'Design',     statuses: ['designing', 'design_review', 'design_iterating', 'design_approved'] },
  { key: 'plan',      title: 'Planning',   statuses: ['planning', 'plan_review'] },
  { key: 'build',     title: 'Building',   statuses: ['building', 'reviewing', 'qa', 'approval'] },
  { key: 'deploy',    title: 'Deploy',     statuses: ['provisioning', 'deploying'] },
  { key: 'live',      title: 'Live',       statuses: ['live'] },
];
