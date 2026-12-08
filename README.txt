ESCAPE THE HAUNTED MANSION - CPSC 481
Brittany Chavez Avila, Justin Carranza & Vanessa Iwaki-Honore

SYSTEM REQUIREMENTS
- Windows 10/11, macOS, or Linux with a desktop display
- Python 3.11 or 3.12
- Library: pygame 2.6.1 (all other imports are in the standard library)

INSTALLATION
1. Unzip the project and open a terminal in the folder containing main.py.
2. Create and activate a virtual environment.
   Windows (Command Prompt):
       py -m venv .venv
       .venv\Scripts\activate.bat
   macOS / Linux:
       python3 -m venv .venv
       source .venv/bin/activate
3. Install the dependency:
       python -m pip install pygame==2.6.1

RUNNING THE GAME
       python main.py

A* VS BFS EVALUATION
       python evaluate.py

AUTOMATED GAMEPLAY EVALUATION
       python trials.py

No environment variables, datasets, accounts, or credentials are needed.

CONTROLS
Menu:  1/2/3 toggle Chaser/Ambusher/Sentinel
       Up/Down ghost speed (every turn or every 2 turns)
       Left/Right random artifacts or fixed seed 481
       Enter start, Esc quit, N mute
Game:  WASD or arrows move, R restart, M or Esc menu,
       H show ghost paths, N mute, Enter restart after a run ends

HOW TO PLAY
Collect 3 artifacts, then leave through the exit. An artifact appears when
you are within 5 tiles; the last appears after you collect the second.
Touching a ghost ends the run.
