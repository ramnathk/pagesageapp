<script lang="ts">
  interface Props {
    currentPage: number;
    totalPages: number;
    hasUnsavedChanges: boolean;
    isSaving: boolean;
  }

  let { currentPage, totalPages, hasUnsavedChanges, isSaving }: Props = $props();

  let pageInputValue = $state(String(currentPage + 1)); // 1-indexed for display

  function handlePrevious() {
    if (currentPage > 0) {
      dispatch('pageChange', { pageIndex: currentPage - 1 });
    }
  }

  function handleNext() {
    if (currentPage < totalPages - 1) {
      dispatch('pageChange', { pageIndex: currentPage + 1 });
    }
  }

  function handleGoToPage() {
    const pageNum = parseInt(pageInputValue, 10);
    if (!isNaN(pageNum) && pageNum >= 1 && pageNum <= totalPages) {
      dispatch('pageChange', { pageIndex: pageNum - 1 });
    } else {
      pageInputValue = String(currentPage + 1);
    }
  }

  function handleInputChange(e: Event) {
    const target = e.target as HTMLInputElement;
    pageInputValue = target.value;
  }

  function handleKeyDown(e: KeyboardEvent) {
    if (e.key === 'Enter') {
      handleGoToPage();
    } else if (e.key === 'Escape') {
      pageInputValue = String(currentPage + 1);
    }
  }

  function dispatch(eventName: string, detail: unknown) {
    const event = new CustomEvent(eventName, { detail });
    window.dispatchEvent(event);
  }
</script>

<div class="page-navigation">
  <button
    onclick={handlePrevious}
    disabled={currentPage === 0 || isSaving}
    title="Previous page (or press P)"
    aria-label="Go to previous page"
    class="nav-button"
  >
    ← Prev
  </button>

  <div class="page-input-group">
    <input
      type="number"
      value={pageInputValue}
      onchange={handleInputChange}
      onkeydown={handleKeyDown}
      min="1"
      max={totalPages}
      disabled={isSaving}
      aria-label="Go to page number"
      class="page-input"
    />
    <span class="page-separator">/</span>
    <span class="page-total">{totalPages}</span>
  </div>

  <button
    onclick={handleNext}
    disabled={currentPage === totalPages - 1 || isSaving}
    title="Next page (or press N)"
    aria-label="Go to next page"
    class="nav-button"
  >
    Next →
  </button>

  <div class="status-indicator" class:unsaved={hasUnsavedChanges} class:saving={isSaving}>
    {#if isSaving}
      <span class="status-text">Saving...</span>
    {:else if hasUnsavedChanges}
      <span class="status-text">Unsaved changes</span>
    {:else}
      <span class="status-text saved">Saved</span>
    {/if}
  </div>
</div>

<style>
  .page-navigation {
    display: flex;
    align-items: center;
    gap: 1rem;
    padding: 0.75rem 1rem;
    background: var(--color-bg-primary, #fff);
    border-bottom: 1px solid var(--color-border, #e0e0e0);
    flex-wrap: wrap;
  }

  .nav-button {
    padding: 0.5rem 1rem;
    border: 1px solid var(--color-border, #d0d0d0);
    border-radius: 4px;
    background: var(--color-bg-secondary, #f8f9fa);
    color: var(--color-text-primary, #000);
    font-size: 0.875rem;
    font-weight: 500;
    cursor: pointer;
    transition: all 200ms;
  }

  .nav-button:hover:not(:disabled) {
    background: var(--color-primary, #0066cc);
    color: white;
    border-color: var(--color-primary, #0066cc);
  }

  .nav-button:active:not(:disabled) {
    transform: scale(0.98);
  }

  .nav-button:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }

  .page-input-group {
    display: flex;
    align-items: center;
    gap: 0.5rem;
  }

  .page-input {
    width: 60px;
    padding: 0.5rem;
    border: 1px solid var(--color-border, #d0d0d0);
    border-radius: 4px;
    font-size: 0.875rem;
    text-align: center;
    font-weight: 500;
  }

  .page-input:focus {
    outline: none;
    border-color: var(--color-primary, #0066cc);
    box-shadow: 0 0 0 2px rgba(0, 102, 204, 0.1);
  }

  .page-input:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }

  .page-separator {
    color: var(--color-text-secondary, #666);
    font-weight: 500;
  }

  .page-total {
    font-size: 0.875rem;
    color: var(--color-text-secondary, #666);
    min-width: 30px;
  }

  .status-indicator {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    margin-left: auto;
    padding: 0.5rem 0.75rem;
    border-radius: 4px;
    font-size: 0.85rem;
    font-weight: 500;
  }

  .status-indicator.saving {
    background: var(--color-info-bg, #e3f2fd);
    color: var(--color-info, #1976d2);
  }

  .status-indicator.unsaved {
    background: var(--color-warning-bg, #fff3e0);
    color: var(--color-warning, #f57c00);
  }

  .status-indicator.saving .status-text,
  .status-indicator.unsaved .status-text {
    animation: pulse 1.5s infinite;
  }

  .status-indicator.saving .status-text::before,
  .status-indicator.unsaved .status-text::before {
    content: '';
    display: inline-block;
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: currentColor;
    margin-right: 0.5rem;
    animation: blink 1.5s infinite;
  }

  .status-text.saved {
    color: var(--color-success, #388e3c);
  }

  .status-text.saved::before {
    content: '✓ ';
    margin-right: 0.25rem;
    color: var(--color-success, #388e3c);
  }

  @keyframes pulse {
    0%,
    100% {
      opacity: 1;
    }
    50% {
      opacity: 0.6;
    }
  }

  @keyframes blink {
    0%,
    50%,
    100% {
      opacity: 1;
    }
    25%,
    75% {
      opacity: 0.3;
    }
  }

  @media (max-width: 768px) {
    .page-navigation {
      gap: 0.5rem;
      padding: 0.5rem;
    }

    .nav-button {
      padding: 0.4rem 0.75rem;
      font-size: 0.8rem;
    }

    .status-indicator {
      margin-left: 0;
      width: 100%;
      justify-content: center;
    }
  }
</style>
