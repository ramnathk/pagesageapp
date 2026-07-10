<script lang="ts">
  import type { AnnotationBlock, LineageEntry, ActorType, Action } from '$lib/types/annotations';
  import { ActorType as ActorTypeEnum, Action as ActionEnum } from '$lib/types/annotations';

  interface Props {
    block: AnnotationBlock | null;
  }

  let { block }: Props = $props();

  function getActorLabel(type: ActorType, id: string): string {
    switch (type) {
      case ActorTypeEnum.AI_OCR:
        return '🤖 AI (OCR)';
      case ActorTypeEnum.AI_LAYOUT:
        return '🤖 AI (Layout)';
      case ActorTypeEnum.USER:
        return `👤 ${id}`;
      case ActorTypeEnum.SYSTEM:
        return '⚙️ System';
      default:
        return `Unknown (${type})`;
    }
  }

  function getActionLabel(action: Action): string {
    return action
      .split('_')
      .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
      .join(' ');
  }

  function formatTime(iso: string): string {
    const date = new Date(iso);
    const now = new Date();
    const diff = now.getTime() - date.getTime();

    if (diff < 60000) {
      return 'just now';
    } else if (diff < 3600000) {
      return `${Math.floor(diff / 60000)}m ago`;
    } else if (diff < 86400000) {
      return `${Math.floor(diff / 3600000)}h ago`;
    } else {
      return date.toLocaleDateString();
    }
  }

  function formatValue(value: unknown): string {
    if (typeof value === 'string') {
      return value.length > 50 ? value.slice(0, 50) + '...' : value;
    } else if (typeof value === 'number') {
      return value.toFixed(2);
    } else if (typeof value === 'object' && value !== null) {
      return JSON.stringify(value).slice(0, 50) + '...';
    }
    return String(value);
  }
</script>

<div class="lineage-panel">
  {#if block}
    <div class="panel-header">
      <h3>Change History</h3>
      <span class="entry-count">{block.lineage.length} entries</span>
    </div>

    <div class="timeline">
      {#if block.lineage.length === 0}
        <div class="empty-state">
          <p>No changes yet</p>
        </div>
      {:else}
        {#each block.lineage as entry, idx (idx)}
          <div class="timeline-entry">
            <div class="timeline-marker" />

            <div class="entry-content">
              <div class="entry-header">
                <span class="actor">
                  {getActorLabel(entry.actor.type, entry.actor.id)}
                </span>
                <span class="action">
                  {getActionLabel(entry.action)}
                </span>
              </div>

              <div class="entry-time">
                {formatTime(entry.timestamp)}
              </div>

              {#if entry.details.description}
                <div class="entry-description">
                  {entry.details.description}
                </div>
              {/if}

              {#if entry.details.before !== undefined || entry.details.after !== undefined}
                <div class="entry-changes">
                  {#if entry.details.before !== undefined}
                    <div class="change-row before">
                      <span class="change-label">From:</span>
                      <code class="change-value">
                        {formatValue(entry.details.before)}
                      </code>
                    </div>
                  {/if}
                  {#if entry.details.after !== undefined}
                    <div class="change-row after">
                      <span class="change-label">To:</span>
                      <code class="change-value">
                        {formatValue(entry.details.after)}
                      </code>
                    </div>
                  {/if}
                </div>
              {/if}
            </div>
          </div>
        {/each}
      {/if}
    </div>

    <div class="panel-footer">
      <div class="footer-stat">
        <span class="stat-label">Created:</span>
        <span class="stat-value">
          {new Date(block.createdAt).toLocaleDateString()}
        </span>
      </div>
      <div class="footer-stat">
        <span class="stat-label">Modified:</span>
        <span class="stat-value">
          {new Date(block.updatedAt).toLocaleDateString()}
        </span>
      </div>
    </div>
  {:else}
    <div class="empty-state full-height">
      <p>Select a block to view history</p>
    </div>
  {/if}
</div>

<style>
  .lineage-panel {
    display: flex;
    flex-direction: column;
    height: 100%;
    background: var(--color-bg-secondary, #f8f9fa);
    border-left: 1px solid var(--color-border, #e0e0e0);
    overflow-y: auto;
  }

  .panel-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 1rem;
    border-bottom: 1px solid var(--color-border, #e0e0e0);
    background: var(--color-bg-primary, #fff);
  }

  .panel-header h3 {
    margin: 0;
    font-size: 1rem;
    font-weight: 600;
  }

  .entry-count {
    font-size: 0.75rem;
    color: var(--color-text-secondary, #666);
    background: var(--color-bg-tertiary, #f5f5f5);
    padding: 0.25rem 0.5rem;
    border-radius: 4px;
  }

  .timeline {
    flex: 1;
    overflow-y: auto;
    padding: 1rem;
  }

  .timeline-entry {
    display: flex;
    gap: 1rem;
    margin-bottom: 1.5rem;
    position: relative;
  }

  .timeline-entry:last-child {
    margin-bottom: 0;
  }

  .timeline-marker {
    width: 12px;
    height: 12px;
    border-radius: 50%;
    background: var(--color-primary, #0066cc);
    border: 2px solid var(--color-bg-secondary, #f8f9fa);
    flex-shrink: 0;
    margin-top: 4px;
    position: relative;
    z-index: 1;
  }

  .timeline-entry:not(:last-child)::before {
    content: '';
    position: absolute;
    left: 5px;
    top: 18px;
    width: 2px;
    height: calc(100% + 1.5rem);
    background: var(--color-border, #e0e0e0);
  }

  .entry-content {
    flex: 1;
    background: var(--color-bg-primary, #fff);
    border: 1px solid var(--color-border, #e0e0e0);
    border-radius: 4px;
    padding: 0.75rem;
  }

  .entry-header {
    display: flex;
    gap: 0.5rem;
    margin-bottom: 0.5rem;
    flex-wrap: wrap;
  }

  .actor {
    font-size: 0.85rem;
    font-weight: 600;
    color: var(--color-text-primary, #000);
  }

  .action {
    font-size: 0.85rem;
    color: var(--color-text-secondary, #666);
    background: var(--color-bg-tertiary, #f5f5f5);
    padding: 0.15rem 0.4rem;
    border-radius: 3px;
  }

  .entry-time {
    font-size: 0.75rem;
    color: var(--color-text-tertiary, #999);
    margin-bottom: 0.5rem;
  }

  .entry-description {
    font-size: 0.875rem;
    color: var(--color-text-primary, #000);
    margin-bottom: 0.5rem;
    font-style: italic;
  }

  .entry-changes {
    margin-top: 0.5rem;
    border-top: 1px solid var(--color-border, #e0e0e0);
    padding-top: 0.5rem;
  }

  .change-row {
    display: flex;
    gap: 0.5rem;
    font-size: 0.8rem;
    margin-bottom: 0.25rem;
  }

  .change-row:last-child {
    margin-bottom: 0;
  }

  .change-label {
    font-weight: 600;
    color: var(--color-text-secondary, #666);
    min-width: 40px;
  }

  .change-value {
    flex: 1;
    background: var(--color-bg-tertiary, #f5f5f5);
    padding: 0.25rem 0.4rem;
    border-radius: 2px;
    font-family: monospace;
    color: var(--color-text-primary, #000);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .change-row.before .change-value {
    color: #666;
    opacity: 0.7;
  }

  .change-row.after .change-value {
    color: var(--color-primary, #0066cc);
  }

  .panel-footer {
    display: flex;
    flex-direction: column;
    gap: 0.5rem;
    padding: 0.75rem 1rem;
    border-top: 1px solid var(--color-border, #e0e0e0);
    background: var(--color-bg-primary, #fff);
    font-size: 0.75rem;
    color: var(--color-text-secondary, #666);
  }

  .footer-stat {
    display: flex;
    justify-content: space-between;
  }

  .stat-label {
    font-weight: 500;
  }

  .stat-value {
    color: var(--color-text-primary, #000);
  }

  .empty-state {
    display: flex;
    align-items: center;
    justify-content: center;
    color: var(--color-text-tertiary, #999);
  }

  .empty-state.full-height {
    flex: 1;
  }

  .empty-state p {
    margin: 0;
  }
</style>
