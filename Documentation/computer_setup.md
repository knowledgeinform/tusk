# Computer Setup

## Windows - APL Build 

1. Install Windows Terminal: https://github.com/microsoft/terminal/releases 
2. Install pyenv-win and version 3.11.7 (<3.12) of Python. You must have admin privileges, be in an admin powershell, and have bit9 permissions. 
   
```
PS U\:> Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope LocalMachine  

PS U\:> Invoke-WebRequest -UseBasicParsing -Uri "https://raw.githubusercontent.com/pyenv-win/pyenv-win/master/pyenv-win/install-pyenv-win.ps1" -OutFile "./install-pyenv-win.ps1"; &"./install-pyenv-win.ps1"

PS U\:> pyenv install 3.11.7

PS U\:> pyenv global 3.11.7
```

2. Install and setup *poetry*: https://gitlab.jhuapl.edu/qpx-core-software/python/poetry-install-instructions 
   1. `pip config set global.index-url https://artifactory.jhuapl.edu/artifactory/api/pypi/python-remote/simple`
   2. `pip install --timeout=100 poetry`
3. Install *Visual Studio Code* and install the following extensions: 
   1. *Python Extension Pack* by Don Jayamanne
   2. *GitLens - Git supercharged* by GitKraken
   3. *GitLab Workflow* by GitLab: https://gitlab.jhuapl.edu/users/sign_in 
      1. Select connect with token option
      2. Provide url as https://gitlab.jhuapl.edu
      3. Create and input access token when prompted
   4. *Better TOML*
4. Install *git*: https://git-scm.com/download/win 
   1. Select setting: "Use Visual Studio Code as Git's default editor"
   2. Select setting: "Adjusting the name of the initial branch in new respositories ==> let git decide"
   3. Configure git config:
         1. `git config user.name <apl-5-2-1>`
         2. `git config user.email <apl-email>`
5. Clone Repository "tusk_software" into `C:\dev`
   1. Login using 5-2-1 and APL Password
   2. Use the *git: clone repository* command and select *GitLab*
   3. Select the "tusk-software" repository
   4. Select the https url
6. Setup poetry
   1. Navigate to `C:\dev\tusk-software\` and run `poetry install` (verify pyproject.toml is in repository).
   2. Change poetry config to install .venv to project directory: `poetry config virtualenvs.in-project true`
   3. To create a virtualenv with a specific python version:
      1. Run `pyenv which python <version_num>` to get the python executable path.
      2. Run `poetry env use <python_executable>` to create the virtual environment
   4. If poetry does not appear in the VSCode Python Environment Manager tab, do the following:
      1. **ctrl+shit+p** and select the **select interpreter** command
      2. Select **enter interpreter path** and browse for Poetry environment: **"~\AppData\Local\pypoetry\cache\virtualenvs"**
      3. Close and open VSCode and Poetry should now appear as an option

### Specific Package Setup

#### uProcess-x64
1. Verify WSL has been installed and Ubuntu WSL V1 is selected and active to run bash scripts from powershell. 
2. Navigate to tusk-software/ directory and run `bash fix_uprocess.sh`
