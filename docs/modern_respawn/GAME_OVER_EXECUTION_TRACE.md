# Phase 1 — Game Over Execution Trace (`SLUS-20983`)

## State Machine (`CGame::gameover` @ `0x00251398`)
When `CGame::reqGameover(int)` (`0x00251198`) is called, `CGame::m_pInstance` (`*(u32*)0x002DD288`) transitions `CGame+0x74` to state `4` (`GAMEOVER`), executing a 10-substate jump table at `0x003CAA30`:

1. `CGame::preGameover` (`0x002511E0`): Fades BGM and SE; notifies `CPlayerCamera::notifyGameOverFadeout` (`0x001E88D8`).
2. `CGame::preFadeGameover` (`0x002514D8`) -> `CGame::fadeGameover` (`0x00251580`): Runs `CFadeIOMask` fade-out and displays the localized Game Over overlay.
3. **Arena Auto-Retake (`Area == 7`):** `CGame::gameover` checks `cur_area == 7` and calls `CGame::retake(0)` (`0x0025148C`) directly without showing the Continue/Quit menu.
4. **Standard Game Over Menu (`Area != 7`):**
   - `CGame::preSelectOverChoices` (`0x00251658`) opens `CTextWnd` (`0x2E00`) with 2 choices:
     - Choice `0`: **Continue / Retry** -> `CGame::selectOverChoices` (`0x002517F0`) calls **`CGame::retake(1)`** at `0x00251838`.
     - Choice `1`: **Quit / Title** -> `CGame::preOverOver` (`0x00251A70`) -> `CGame::overOver` (`0x00251AC0`) -> `CBF2App::_reqSoftReset`.
5. `CGame::preOverSavePoint` (`0x00251A60`) and `CGame::overSavePoint` (`0x00251A68`) are empty stubs left over from development.
