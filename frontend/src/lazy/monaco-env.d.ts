// Vite worker imports used by the lazy Monaco chunk.
declare module "*?worker" {
  const WorkerConstructor: new () => Worker;
  export default WorkerConstructor;
}
