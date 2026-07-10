<script lang="ts">
  import type { AnnotationBlock, BlockRole, Language } from '$lib/types/annotations';
  import { BlockRole as BlockRoleEnum, Language as LanguageEnum } from '$lib/types/annotations';

  interface Props {
    block: AnnotationBlock | null;
  }

  let { block }: Props = $props();

  const roleOptions = Object.values(BlockRoleEnum);
  const languageOptions = Object.values(LanguageEnum);

  function handleRoleChange(role: string) {
    if (block) {
      const updatedBlock = {
        ...block,
        content: { ...block.content, role: role as BlockRole },
      };
      dispatch('contentChanged', { block: updatedBlock });
    }
  }

  function handleLanguageChange(language: string) {
    if (block) {
      const updatedBlock = {
        ...block,
        content: { ...block.content, language: language as Language },
      };
      dispatch('contentChanged', { block: updatedBlock });
    }
  }

  function handleTextChange(text: string) {
    if (block) {
      const updatedBlock = {
        ...block,
        content: { ...block.content, text },
      };
      dispatch('contentChanged', { block: updatedBlock });
    }
  }

  function dispatch(
    eventName: string,
    detail: unknown
  ) {
    const event = new CustomEvent(eventName, { detail });
    window.dispatchEvent(event);
  }
</script>

<div class="metadata-panel">
  {#if block}
    <div class="panel-header">
      <h3>Block Properties</h3>
      <span class="block-id">{block.id.slice(0, 8)}</span>
    </div>

    <fieldset>
      <legend>Text Content</legend>
      <textarea
        value={block.content.text}
        onchange={(e) => handleTextChange(e.target.value)}
        placeholder="Enter corrected text..."
        rows="4"
      />
    </fieldset>

    <fieldset>
      <legend>Semantic Metadata</legend>

      <div class="form-group">
        <label for="role-select">Block Role</label>
        <select
          id="role-select"
          value={block.content.role}
          onchange={(e) => handleRoleChange(e.target.value)}
        >
          {#each roleOptions as role}
            <option value={role}>
              {role
                .split('_')
                .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
                .join(' ')}
            </option>
          {/each}
        </select>
      </div>

      <div class="form-group">
        <label for="language-select">Language</label>
        <select
          id="language-select"
          value={block.content.language}
          onchange={(e) => handleLanguageChange(e.target.value)}
        >
          {#each languageOptions as lang}
            <option value={lang}>
              {lang.charAt(0).toUpperCase() + lang.slice(1)}
            </option>
          {/each}
        </select>
      </div>

      <div class="form-group">
        <label for="confidence">OCR Confidence</label>
        <div class="confidence-display">
          <div
            class="confidence-bar"
            class:low={block.content.confidence < 0.7}
            class:medium={block.content.confidence >= 0.7 &&
              block.content.confidence < 0.9}
            class:high={block.content.confidence >= 0.9}
            style="width: {block.content.confidence * 100}%"
          />
        </div>
        <span class="confidence-value">
          {(block.content.confidence * 100).toFixed(0)}%
        </span>
      </div>
    </fieldset>

    <fieldset>
      <legend>Geometry</legend>
      <div class="geometry-display">
        <div class="coord-pair">
          <span class="label">X:</span>
          <span class="value">{block.geometry.x}</span>
        </div>
        <div class="coord-pair">
          <span class="label">Y:</span>
          <span class="value">{block.geometry.y}</span>
        </div>
        <div class="coord-pair">
          <span class="label">W:</span>
          <span class="value">{block.geometry.width}</span>
        </div>
        <div class="coord-pair">
          <span class="label">H:</span>
          <span class="value">{block.geometry.height}</span>
        </div>
        <div class="coord-pair">
          <span class="label">Rot:</span>
          <span class="value">{block.geometry.rotation}°</span>
        </div>
      </div>
      <p class="help-text">Normalized coordinates (0-1000 scale)</p>
    </fieldset>

    <div class="panel-footer">
      <span class="updated-time">
        Updated {new Date(block.updatedAt).toLocaleTimeString()}
      </span>
    </div>
  {:else}
    <div class="empty-state">
      <p>Select a block to view properties</p>
    </div>
  {/if}
</div>

<style>
  .metadata-panel {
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

  .block-id {
    font-size: 0.75rem;
    color: var(--color-text-secondary, #666);
    font-family: monospace;
  }

  fieldset {
    border: none;
    padding: 1rem;
    margin: 0;
    border-bottom: 1px solid var(--color-border, #e0e0e0);
  }

  legend {
    font-size: 0.875rem;
    font-weight: 600;
    margin-bottom: 0.75rem;
    color: var(--color-text-primary, #000);
  }

  .form-group {
    margin-bottom: 1rem;
  }

  .form-group:last-child {
    margin-bottom: 0;
  }

  label {
    display: block;
    font-size: 0.875rem;
    font-weight: 500;
    margin-bottom: 0.5rem;
    color: var(--color-text-primary, #000);
  }

  select,
  textarea {
    width: 100%;
    padding: 0.5rem;
    border: 1px solid var(--color-border, #d0d0d0);
    border-radius: 4px;
    font-size: 0.875rem;
    font-family: inherit;
    background: white;
  }

  select {
    cursor: pointer;
  }

  textarea {
    resize: none;
    font-family: monospace;
  }

  select:focus,
  textarea:focus {
    outline: none;
    border-color: var(--color-primary, #0066cc);
    box-shadow: 0 0 0 2px rgba(0, 102, 204, 0.1);
  }

  .confidence-display {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    margin-bottom: 0.5rem;
  }

  .confidence-bar {
    height: 8px;
    border-radius: 4px;
    flex: 1;
    min-width: 100px;
    background: #f0f0f0;
    transition: background-color 200ms;
  }

  .confidence-bar.low {
    background: #dc3545;
  }

  .confidence-bar.medium {
    background: #ffc107;
  }

  .confidence-bar.high {
    background: #28a745;
  }

  .confidence-value {
    font-size: 0.875rem;
    font-weight: 600;
    color: var(--color-text-secondary, #666);
    min-width: 40px;
  }

  .geometry-display {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0.75rem;
    padding: 0.75rem;
    background: var(--color-bg-tertiary, #f5f5f5);
    border-radius: 4px;
  }

  .coord-pair {
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 0.875rem;
  }

  .coord-pair .label {
    font-weight: 600;
    color: var(--color-text-secondary, #666);
  }

  .coord-pair .value {
    font-family: monospace;
    font-weight: 500;
    color: var(--color-text-primary, #000);
  }

  .help-text {
    font-size: 0.75rem;
    color: var(--color-text-tertiary, #999);
    margin: 0.5rem 0 0 0;
  }

  .panel-footer {
    padding: 0.75rem 1rem;
    border-top: 1px solid var(--color-border, #e0e0e0);
    background: var(--color-bg-primary, #fff);
    margin-top: auto;
    font-size: 0.75rem;
    color: var(--color-text-secondary, #666);
  }

  .updated-time {
    display: block;
    text-align: right;
  }

  .empty-state {
    display: flex;
    align-items: center;
    justify-content: center;
    flex: 1;
    color: var(--color-text-tertiary, #999);
  }

  .empty-state p {
    margin: 0;
  }
</style>
