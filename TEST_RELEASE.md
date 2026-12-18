# WindLab 0.7 experimental test release source
This is a build-ready source package, NOT a compiled installer. CPU-only packaged target; GPU remains experimental and not bundled. STEP packaging and Windows execution require verification. No external viewer is needed for model preview and velocity/pressure slices. No validated aerodynamic forces, moving ground, turbulence, or realistic Reynolds matching. Do not use for engineering decisions.

## Build without installing development tools on your PC
Create a private GitHub repository. Extract this ZIP and upload all contents of its root, including `.github/workflows/windows.yml` (create this file using GitHub's Add file if hidden). In Actions select Windows standalone build, Run workflow (or use the push-triggered run). After a successful run download WindLab-Windows-Setup artifact, extract it, and run WindLab_Setup.exe. The workflow is unexecuted here; failures may require corrections. The installer is unsigned. Review build logs and test on clean Windows before distribution.

## First test
Launch, Load assembly (included sphere), Run independent CFD using defaults. Inspect velocity/pressure slices, choose axis and move slider. Results also saved under your home directory in WindLab_results. Geometry preview is interactive using Matplotlib mouse controls; large meshes are sampled for display only. For cars select correct source units and begin at resolution 12. Watertight geometry required.
