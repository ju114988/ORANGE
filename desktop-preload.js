const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("orangeDesktop", {
  platform: process.platform,
  mode: "electron",
  saveDbConfig: (config) => ipcRenderer.invoke("save-db-config", config)
});
