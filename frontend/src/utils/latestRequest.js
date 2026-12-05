// Ignore superseded responses even when a transport cannot honor AbortSignal.
export function createLatestRequestScope() {
  let activeController = null;
  const cancel = () => {
    if (!activeController) return false;
    activeController.abort();
    activeController = null;
    return true;
  };

  return {
    cancel,
    async run(load, { onSuccess, onError, onSettled }) {
      cancel();
      const controller = new AbortController();
      activeController = controller;
      const isCurrent = () => activeController === controller && !controller.signal.aborted;
      try {
        const data = await load(controller.signal);
        if (isCurrent()) onSuccess(data);
      } catch (error) {
        if (isCurrent()) onError(error);
      } finally {
        if (activeController === controller) {
          activeController = null;
          onSettled();
        }
      }
    },
  };
}
