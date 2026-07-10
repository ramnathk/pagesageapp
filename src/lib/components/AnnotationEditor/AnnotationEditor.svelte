<script lang="ts">
  import { onMount } from 'svelte';
  import type { AnnotationBlock, BlockGeometry } from '$lib/types/annotations';
  import GlassPaneOverlay from './GlassPaneOverlay.svelte';
  import BlockMetadataPanel from './BlockMetadataPanel.svelte';
  import PageNavigation from './PageNavigation.svelte';
  import LineagePanel from './LineagePanel.svelte';
  import { annotationService } from '$lib/services/annotationService';
  import { editorStore } from '$lib/stores/editorStore';

  let pageNumber = 1;
  let pageImage: string;
  let blocks: AnnotationBlock[] = [];
  let selectedBlockId: string | null = null;
  let isDirty = false;
  let autoSaveTimer: number;
  let isSaving = false;
  let lastSaved = new Date();

  // Load page on mount
  onMount(async () => {
    await loadPage(pageNumber);
  });

  async function loadPage(pageNum: number) {
    try {
      const response = await annotationService.loadPage(pageNum);
      blocks = response.blocks;
      pageImage = response.imageUrl;
      selectedBlockId = null;
      isDirty = false;
      lastSaved = new Date();
    } catch (error) {
      console.error('Failed to load page:', error);
    }
  }

  function handleBlockSelected(event: CustomEvent<string>) {
    selectedBlockId = event.detail;
  }

  function handleBlockGeometryChanged(event: CustomEvent<{ blockId: string; geometry: BlockGeometry }>) {
    const { blockId, geometry } = event.detail;
    const blockIndex = blocks.findIndex((b) => b.blockId === blockId);
    if (blockIndex !== -1) {
      blocks[blockIndex].geometry = geometry;
      markDirty();
    }
  }

  function handleBlockContentChanged(event: CustomEvent<{ blockId: string; content: AnnotationBlock['content'] }>) {
    const { blockId, content } = event.detail;
    const blockIndex = blocks.findIndex((b) => b.blockId === blockId);
    if (blockIndex !== -1) {
      blocks[blockIndex].content = content;
      markDirty();
    }
  }

  function handleBlockDeleted(event: CustomEvent<string>) {
    const blockId = event.detail;
    const blockIndex = blocks.findIndex((b) => b.blockId === blockId);
    if (blockIndex !== -1) {
      blocks.splice(blockIndex, 1);
      if (selectedBlockId === blockId) {
        selectedBlockId = null;
      }
      markDirty();
    }
  }

  function markDirty() {
    isDirty = true;
    scheduleAutoSave();
  }

  function scheduleAutoSave() {
    clearTimeout(autoSaveTimer);
    autoSaveTimer = window.setTimeout(async () => {
      if (isDirty) {
        await saveChanges();
      }
    }, 30000); // 30 seconds
  }

  async function saveChanges() {
    if (!isDirty || isSaving) return;

    isSaving = true;
    try {
      await annotationService.savePage(pageNumber, blocks);
      isDirty = false;
      lastSaved = new Date();
    } catch (error) {
      console.error('Failed to save changes:', error);
    } finally {
      isSaving = false;
    }
  }

  async function handleNextPage() {
    if (isDirty) {
      await saveChanges();
    }
    pageNumber++;
    await loadPage(pageNumber);
  }

  async function handlePreviousPage() {
    if (isDirty) {
      await saveChanges();
    }
    pageNumber--;
    await loadPage(pageNumber);
  }

  const selectedBlock = blocks.find((b) => b.blockId === selectedBlockId);
</script>

<div class="annotation-editor">
  <!-- Header -->
  <header class="editor-header">
    <h1>Annotation Editor</h1>
    <div class="status-bar">
      <div class="page-info">Page {pageNumber}</div>
      <div class="save-status">
        {#if isSaving}
          <span class="saving">Saving...</span>
        {:else if isDirty}
          <span class="dirty">Unsaved changes</span>
        {:else}
          <span class="saved">Saved {getTimeAgo(lastSaved)}</span>
        {/if}
      </div>
      <button
        class="save-button"
        on:click={saveChanges}
        disabled={!isDirty || isSaving}
      >
        Save Now
      </button>
    </div>
  </header>

  <!-- Main Content -->
  <div class="editor-content">
    <!-- Image with SVG Overlay (Glass Pane) -->
    <div class="canvas-area">
      <div class="image-container">
        <img src={pageImage} alt="Page {pageNumber}" />
        <GlassPaneOverlay
          {blocks}
          {selectedBlockId}
          on:blockSelected={handleBlockSelected}
          on:geometryChanged={handleBlockGeometryChanged}
        />
      </div>
    </div>

    <!-- Right Sidebar -->
    <aside class="sidebar">
      {#if selectedBlock}
        <!-- Block Metadata Panel -->
        <div class="panel">
          <h3>Block Properties</h3>
          <BlockMetadataPanel
            block={selectedBlock}
            on:contentChanged={handleBlockContentChanged}
            on:deleted={handleBlockDeleted}
          />
        </div>

        <!-- Lineage Panel -->
        <div class="panel">
          <h3>Change History</h3>
          <LineagePanel block={selectedBlock} />
        </div>
      {:else}
        <div class="no-selection">
          <p>Click a box to view and edit its properties</p>
        </div>
      {/if}
    </aside>
  </div>

  <!-- Footer -->
  <footer class="editor-footer">
    <PageNavigation
      {pageNumber}
      on:nextPage={handleNextPage}
      on:previousPage={handlePreviousPage}
    />
  </footer>
</div>

<style>
  .annotation-editor {
    display: flex;
    flex-direction: column;
    height: 100vh;
    background: #f5f5f5;
  }

  .editor-header {
    background: white;
    border-bottom: 1px solid #e0e0e0;
    padding: 1rem;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }

  .editor-header h1 {
    margin: 0;
    font-size: 1.5rem;
  }

  .status-bar {
    display: flex;
    gap: 1rem;
    align-items: center;
  }

  .page-info {
    font-size: 0.9rem;
    color: #666;
  }

  .save-status {
    font-size: 0.85rem;
  }

  .saving {
    color: #ff9800;
    font-weight: 500;
  }

  .dirty {
    color: #f44336;
    font-weight: 500;
  }

  .saved {
    color: #4caf50;
  }

  .save-button {
    padding: 0.5rem 1rem;
    background: #2196f3;
    color: white;
    border: none;
    border-radius: 4px;
    cursor: pointer;
    font-size: 0.9rem;
  }

  .save-button:disabled {
    background: #ccc;
    cursor: not-allowed;
  }

  .editor-content {
    display: flex;
    flex: 1;
    min-height: 0;
    gap: 1rem;
    padding: 1rem;
  }

  .canvas-area {
    flex: 1;
    background: white;
    border-radius: 4px;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
    overflow: auto;
    display: flex;
    align-items: center;
    justify-content: center;
  }

  .image-container {
    position: relative;
    display: inline-block;
  }

  .image-container img {
    max-width: 100%;
    height: auto;
    display: block;
  }

  .sidebar {
    width: 320px;
    background: white;
    border-radius: 4px;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
    overflow-y: auto;
    padding: 1rem;
  }

  .panel {
    margin-bottom: 2rem;
  }

  .panel h3 {
    margin: 0 0 1rem 0;
    font-size: 1rem;
    color: #333;
    border-bottom: 1px solid #e0e0e0;
    padding-bottom: 0.5rem;
  }

  .no-selection {
    display: flex;
    align-items: center;
    justify-content: center;
    height: 100%;
    text-align: center;
    color: #999;
  }

  .editor-footer {
    background: white;
    border-top: 1px solid #e0e0e0;
    padding: 1rem;
    display: flex;
    justify-content: center;
  }

  @media (max-width: 1200px) {
    .editor-content {
      flex-direction: column;
    }

    .sidebar {
      width: 100%;
      max-height: 300px;
    }
  }
</style>
