// Shared drag-and-drop configuration for the workbench islands.
//
// @dnd-kit/core 6.3.1 (MIT, Copyright (c) 2021 Claudéric Demers) is
// the single drag-and-drop authority in the workbench: task board
// (task-island) and employee-to-Space (org-stage-island) both build
// on it directly. No hand-written sortable/drag logic lives in the
// islands; the composer's file dragover handler is file intake, not
// item dragging, and stays separate. This module only holds the
// shared sensor set and Chinese screen-reader announcements so the
// two surfaces behave identically.
import {
  KeyboardSensor,
  PointerSensor,
  pointerWithin,
  rectIntersection,
  useSensor,
  useSensors,
  type Announcements,
  type CollisionDetection,
} from "@dnd-kit/core";

// Pointer drags need a small travel distance first so plain clicks
// on cards/nodes (open detail / open chat) keep working; keyboard
// drags lift with Space/Enter on the drag handle, move with arrow
// keys, drop with Space/Enter, cancel with Escape (dnd-kit
// KeyboardSensor defaults). Menu/select alternatives stay in place
// for every drag action.
export function useJarvisDndSensors() {
  return useSensors(
    useSensor(PointerSensor, {
      activationConstraint: { distance: 6 },
    }),
    useSensor(KeyboardSensor),
  );
}

export function jarvisDndAnnouncements(
  labelOf: (id: string) => string,
): Announcements {
  return {
    onDragStart: ({ active }) => `已拿起${labelOf(String(active.id))}。`,
    onDragOver: ({ active, over }) =>
      over
        ? `${labelOf(String(active.id))}已移到${labelOf(String(over.id))}上方。`
        : `${labelOf(String(active.id))}不在可放下的位置上方。`,
    onDragEnd: ({ active, over }) =>
      over
        ? `${labelOf(String(active.id))}已放下到${labelOf(String(over.id))}。`
        : `${labelOf(String(active.id))}已放回原处。`,
    onDragCancel: ({ active }) =>
      `已取消拖动，${labelOf(String(active.id))}回到原处。`,
  };
}

export const JARVIS_DND_INSTRUCTIONS =
  "按空格或回车拿起，用方向键移动，再按空格或回车放下，按 Esc 取消。";

// Pointer drags resolve by pointer position first: the draggable
// card/node rect is much larger than employee/Space chips, so pure
// rectIntersection can pick a neighbouring chip the card merely
// overlaps. Keyboard drags have no pointer, so they fall back to
// rectIntersection. (dnd-kit documented composition.)
export const jarvisCollisionDetection: CollisionDetection = (args) => {
  const pointerCollisions = pointerWithin(args);
  return pointerCollisions.length > 0
    ? pointerCollisions
    : rectIntersection(args);
};
