from game import *

os.environ['SDL_VIDEO_CENTERED'] = '1'

def main():
    game = Game(SCREEN_WIDTH, SCREEN_HEIGHT, sprites_dir="assets")
    game.play()

if __name__ == "__main__":
    main()