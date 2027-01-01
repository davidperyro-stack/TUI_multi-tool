# multitool

A small app that runs in your terminal on Linux. With it you can:

- close apps that are frozen or using too much memory
- see what is filling your disk and clean it up
- check your internet connection

## How to install

- Step 1: Install Python.** You may already have it.

Arch Linux:

```
sudo pacman -S python
```

Ubuntu, Debian or Mint:

```
sudo apt install python3 python3-venv
```

- Step 2: Download the zip file. --- > https://github.com/davidperyro-stack/TUI_multi-tool/releases/tag/v1.0

- Step 3: Unzip it.** Right-click the downloaded file and choose the option to extract it.

- Step 4: Open a terminal in the new folder.** Open the folder, right-click an empty space and choose **Open Terminal Here**.

- Step 5: Start the app.

```
bash run.sh
```

<img width="1920" height="1032" alt="Screenshot_20270101_033241" src="https://github.com/user-attachments/assets/7eb2dc47-cdfc-4db5-b4ca-c947ff10afc6" />


*The first start needs internet and takes a little longer. Next time, repeat only steps 4 and 5.*

## Keys

| Key | What it does |
|-----|--------------|
| 1 | Tasks tab |
| 2 | Disk tab |
| 3 | Network tab |
| k | close the selected app |
| r | refresh Tasks or Network |
| d | move a folder to the Trash |
| p | switch to another partition |
| e | empty the Trash |
| c | clear some caches |
| y / n | answer yes or no |
| q | quit |

Use the arrow keys to move in a list. If they don't work, click the list first.

## contact

for feedback or reporting bugs contact me on
- slack (if youre part of hackclub): @davidperyro
- gmail: davidperyro@gmail.com

## AI DECLERATION
- claude used for network tab and task tab and fixing bugs (such as main.py suddenly wont work and even not give the reason for the error)
- copilot for auto completing code
