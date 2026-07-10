<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import type { AnnotationBlock, BlockGeometry } from '$lib/types/annotations';

  interface Props {
    blocks: AnnotationBlock[];
    selectedBlockId: string | null;
  }

  let { blocks = $bindable(), selectedBlockId = $bindable() }: Props = $props();

  const dispatch = createEventDispatcher();

  let svgElement: SVGSVGElement;
  let draggedBlockId: string | null = null;
  let draggedHandle: string | null = null;
  let dragStart = { x: 0, y: 0 };
  let imageWidth = 2400;
  let imageHeight = 3200;

  // Convert normalized (0-1000) to SVG pixels
  function normToSvg(norm: number, dimension: 'width' | 'height'): number {
    const max = dimension === 'width' ? imageWidth : imageHeight;
    return (norm / 1000) * max;
  }

  // Convert SVG pixels to normalized (0-1000)
  function svgToNorm(px: number, dimension: 'width' | 'height'): number {
    const max = dimension === 'width' ? imageWidth : imageHeight;
    return (px / max) * 1000;
  }

  function getBlockColor(block: AnnotationBlock): string {
    const confidence = block.content.confidence;
    if (confidence < 0.7) return '#ef5350'; // Red
    if (confidence < 0.9) return '#fdd835'; // Yellow
    return '#66bb6a'; // Green
  }

  function handleBlockMouseDown(e: MouseEvent, blockId: string) {
    if (!svgElement) return;
    
    e.preventDefault();
    draggedBlockId = blockId;
    selectedBlockId = blockId;
    dispatch('blockSelected', blockId);

    const rect = svgElement.getBoundingClientRect();
    dragStart = {
      x: e.clientX - rect.left,
      y: e.clientY - rect.top,
    };
  }

  function handleHandleMouseDown(e: MouseEvent, blockId: string, handle: string) {
    e.preventDefault();
    e.stopPropagation();
    draggedBlockId = blockId;
    draggedHandle = handle;
    selectedBlockId = blockId;

    const rect = svgElement.getBoundingClientRect();
    dragStart = {
      x: e.clientX - rect.left,
      y: e.clientY - rect.top,
    };
  }

  function handleMouseMove(e: MouseEvent) {
    if (!draggedBlockId || !svgElement) return;

    const rect = svgElement.getBoundingClientRect();
    const currentX = e.clientX - rect.left;
    const currentY = e.clientY - rect.top;
    const deltaX = currentX - dragStart.x;
    const deltaY = currentY - dragStart.y;

    const blockIndex = blocks.findIndex((b) => b.blockId === draggedBlockId);
    if (blockIndex === -1) return;

    const block = blocks[blockIndex];
    const newGeometry = { ...block.geometry };

    if (draggedHandle) {
      // Resizing
      const deltaXNorm = svgToNorm(deltaX, 'width');
      const deltaYNorm = svgToNorm(deltaY, 'height');

      switch (draggedHandle) {
        case 'nw':
          newGeometry.x += deltaXNorm;
          newGeometry.y += deltaYNorm;
          newGeometry.width -= deltaXNorm;
          newGeometry.height -= deltaYNorm;
          break;
        case 'ne':
          newGeometry.y += deltaYNorm;
          newGeometry.width += deltaXNorm;
          newGeometry.height -= deltaYNorm;
          break;
        case 'sw':
          newGeometry.x += deltaXNorm;
          newGeometry.width -= deltaXNorm;
          newGeometry.height += deltaYNorm;
          break;
        case 'se':
          newGeometry.width += deltaXNorm;
          newGeometry.height += deltaYNorm;
          break;
        case 'n':
          newGeometry.y += deltaYNorm;
          newGeometry.height -= deltaYNorm;
          break;
        case 's':
          newGeometry.height += deltaYNorm;
          break;
        case 'w':
          newGeometry.x += deltaXNorm;
          newGeometry.width -= deltaXNorm;
          break;
        case 'e':
          newGeometry.width += deltaXNorm;
          break;
      }
    } else {
      // Moving
      const deltaXNorm = svgToNorm(deltaX, 'width');
      const deltaYNorm = svgToNorm(deltaY, 'height');
      newGeometry.x += deltaXNorm;
      newGeometry.y += deltaYNorm;
    }

    // Validate boundaries
    newGeometry.x = Math.max(0, Math.min(1000 - newGeometry.width, newGeometry.x));
    newGeometry.y = Math.max(0, Math.min(1000 - newGeometry.height, newGeometry.y));
    newGeometry.width = Math.max(10, Math.min(1000 - newGeometry.x, newGeometry.width));
    newGeometry.height = Math.max(10, Math.min(1000 - newGeometry.y, newGeometry.height));

    blocks[blockIndex].geometry = newGeometry;
    dragStart = { x: currentX, y: currentY };
  }

  function handleMouseUp() {
    if (draggedBlockId) {
      const block = blocks.find((b) => b.blockId === draggedBlockId);
      if (block) {
        dispatch('geometryChanged', { blockId: draggedBlockId, geometry: block.geometry });
      }
    }
    draggedBlockId = null;
    draggedHandle = null;
  }

  function renderHandle(handleId: string, x: number, y: number) {
    return `
      <circle
        cx="${x}"
        cy="${y}"
        r="6"
        fill="white"
        stroke="#2196f3"
        stroke-width="2"
        cursor="${getCursor(handleId)}"
        class="resize-handle"
        data-handle="${handleId}"
      />
    `;
  }

  function getCursor(handle: string): string {
    const cursors: Record<string, string> = {
      nw: 'nwse-resize',
      ne: 'nesw-resize',
      sw: 'nesw-resize',
      se: 'nwse-resize',
      n: 'ns-resize',
      s: 'ns-resize',
      w: 'ew-resize',
      e: 'ew-resize',
    };
    return cursors[handle] || 'move';
  }
</script>

<svg
  bind:this={svgElement}
  class="glass-pane"
  {imageWidth}
  {imageHeight}
  viewBox="0 0 {imageWidth} {imageHeight}"
  on:mousemove={handleMouseMove}
  on:mouseup={handleMouseUp}
  on:mouseleave={handleMouseUp}
  role="complementary"
  aria-label="Annotation overlay"
>
  <!-- SVG Rectangles for each block -->
  {#each blocks as block (block.blockId)}
    {@const x = normToSvg(block.geometry.x, 'width')}
    {@const y = normToSvg(block.geometry.y, 'height')}
    {@const w = normToSvg(block.geometry.width, 'width')}
    {@const h = normToSvg(block.geometry.height, 'height')}
    {@const color = getBlockColor(block)}
    {@const strokeWidth = selectedBlockId === block.blockId ? 3 : 1.5}
    {@const isSelected = selectedBlockId === block.blockId}

    <g
      class="block"
      class:selected={isSelected}
      on:mousedown={(e) => handleBlockMouseDown(e, block.blockId)}
      on:keydown={(e) => {
        if (e.key === 'Delete') {
          dispatch('blockDeleted', block.blockId);
        }
      }}
      role="button"
      tabindex="0"
      aria-label="{block.content.role}: {block.content.text.corrected.substring(0, 30)}..."
    >
      <!-- Main Rectangle -->
      <rect
        {x}
        {y}
        width={w}
        height={h}
        fill="none"
        stroke={color}
        stroke-width={strokeWidth}
        rx="2"
        class="block-rect"
      />

      <!-- Label -->
      <text
        x={x + 4}
        y={y - 4}
        font-size="12"
        fill={color}
        font-weight="bold"
        class="block-label"
      >
        {block.content.role.substring(0, 3).toUpperCase()}
        {#if block.content.confidence}
          ({(block.content.confidence * 100).toFixed(0)}%)
        {/if}
      </text>

      <!-- Resize Handles (only if selected) -->
      {#if isSelected}
        <!-- Corner handles -->
        <circle
          cx={x}
          cy={y}
          r="6"
          fill="white"
          stroke="#2196f3"
          stroke-width="2"
          cursor="nwse-resize"
          class="resize-handle"
          on:mousedown={(e) => handleHandleMouseDown(e, block.blockId, 'nw')}
        />
        <circle
          cx={x + w}
          cy={y}
          r="6"
          fill="white"
          stroke="#2196f3"
          stroke-width="2"
          cursor="nesw-resize"
          class="resize-handle"
          on:mousedown={(e) => handleHandleMouseDown(e, block.blockId, 'ne')}
        />
        <circle
          cx={x}
          cy={y + h}
          r="6"
          fill="white"
          stroke="#2196f3"
          stroke-width="2"
          cursor="nesw-resize"
          class="resize-handle"
          on:mousedown={(e) => handleHandleMouseDown(e, block.blockId, 'sw')}
        />
        <circle
          cx={x + w}
          cy={y + h}
          r="6"
          fill="white"
          stroke="#2196f3"
          stroke-width="2"
          cursor="nwse-resize"
          class="resize-handle"
          on:mousedown={(e) => handleHandleMouseDown(e, block.blockId, 'se')}
        />

        <!-- Edge handles -->
        <circle
          cx={x + w / 2}
          cy={y}
          r="5"
          fill="white"
          stroke="#2196f3"
          stroke-width="1.5"
          cursor="ns-resize"
          class="resize-handle"
          on:mousedown={(e) => handleHandleMouseDown(e, block.blockId, 'n')}
        />
        <circle
          cx={x + w / 2}
          cy={y + h}
          r="5"
          fill="white"
          stroke="#2196f3"
          stroke-width="1.5"
          cursor="ns-resize"
          class="resize-handle"
          on:mousedown={(e) => handleHandleMouseDown(e, block.blockId, 's')}
        />
        <circle
          cx={x}
          cy={y + h / 2}
          r="5"
          fill="white"
          stroke="#2196f3"
          stroke-width="1.5"
          cursor="ew-resize"
          class="resize-handle"
          on:mousedown={(e) => handleHandleMouseDown(e, block.blockId, 'w')}
        />
        <circle
          cx={x + w}
          cy={y + h / 2}
          r="5"
          fill="white"
          stroke="#2196f3"
          stroke-width="1.5"
          cursor="ew-resize"
          class="resize-handle"
          on:mousedown={(e) => handleHandleMouseDown(e, block.blockId, 'e')}
        />
      {/if}
    </g>
  {/each}
</svg>

<style>
  .glass-pane {
    position: absolute;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    background: rgba(0, 0, 0, 0.02);
    cursor: pointer;
  }

  .glass-pane :global(.block) {
    cursor: move;
  }

  .glass-pane :global(.block-rect) {
    transition: stroke-width 0.1s ease;
  }

  .glass-pane :global(.block.selected .block-rect) {
    stroke-width: 3;
  }

  .glass-pane :global(.resize-handle) {
    pointer-events: auto;
    cursor: pointer;
  }

  .glass-pane :global(.resize-handle:hover) {
    stroke-width: 3;
  }

  .glass-pane :global(.block-label) {
    pointer-events: none;
    user-select: none;
    text-shadow: 0 0 3px white, 0 0 3px white;
  }
</style>
