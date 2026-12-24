import os

from settings import ROOT_DIR

os.chdir(ROOT_DIR)

from game import Game

if __name__ == "__main__":
    game = Game() 
    game.run()
