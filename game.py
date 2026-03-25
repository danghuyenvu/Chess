import pygame
import sys, os
from pygame.locals import *
from settings import *
from concurrent.futures import ThreadPoolExecutor

#---------------------------------------------------
#                 CHESS STUFFS
#---------------------------------------------------
class Board:
    def __init__(self, shown=True, asset=None):
        self.rows = 8
        self.cols = 8
        self.grid = [[None for _ in range(self.cols)] for _ in range(self.rows)]
        self.shown = shown
        self.black_pieces = []
        self.white_pieces = []
        self.turn = True
        self.game_end = False
        self.chosen_piece = None
        self.high_lights = []
        self.asset = asset
        self.init_board(asset)
    
    def place_piece(self, piece, row, col):
        self.grid[row][col] = piece
        piece.set_pos((row, col))
        if piece.color:
            self.white_pieces.append(piece)
        else:
            self.black_pieces.append(piece)

    def move_piece(self, piece, row, col):
        target = self.grid[row][col]
        self.grid[row][col] = piece
        self.grid[piece.row][piece.col] = None
        piece.set_pos((row, col))

        #check promotion
        if self.can_promote(piece):
            self.promotion(piece)

        return target

    def can_promote(self, piece):
        if isinstance(piece, Pawn):
            if piece.color and piece.row == 0 or not piece.color and piece.row == 7:
                return True
        return False
    
    def promotion(self, piece):
        # Create a simple menu overlay
        screen = pygame.display.get_surface()
        font = pygame.font.SysFont(None, 48)

        options = ["Queen", "Rook", "Bishop", "Knight"]
        buttons = []
        width, height = 200, 60
        start_x, start_y = 100, 100

        for i, option in enumerate(options):
            rect = pygame.Rect(start_x, start_y + i * (height + 20), width, height)
            buttons.append((rect, option))

        choosing = True
        while choosing:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    mx, my = event.pos
                    for rect, option in buttons:
                        if rect.collidepoint(mx, my):
                            self.replace_pawn(piece, option)
                            choosing = False

            # Draw overlay
            screen.fill((50, 50, 50))
            for rect, option in buttons:
                pygame.draw.rect(screen, (200, 200, 200), rect)
                text = font.render(option, True, (0, 0, 0))
                text_rect = text.get_rect(center=rect.center)
                screen.blit(text, text_rect)

            pygame.display.flip()

    def replace_pawn(self, pawn, choice):
        row, col = pawn.get_pos()
        if choice == "Rook":
            new_piece = Rook("white-rook" if pawn.color else "black-rook", self.asset)
        elif choice == "Bishop":
            new_piece = Bishop("white-bishop" if pawn.color else "black-bishop", self.asset)
        elif choice == "Knight":
            new_piece = Knight("white-knight" if pawn.color else "black-knight", self.asset)
        else:
            new_piece = Queen("white-queen" if pawn.color else "black-queen", self.asset)

        self.grid[row][col] = new_piece
        new_piece.set_pos((row, col))

        if pawn.color:
            self.white_pieces.remove(pawn)
            self.white_pieces.append(new_piece)
        else:
            self.black_pieces.remove(pawn)
            self.black_pieces.append(new_piece)

    def can_move(self, row, col):
        """just checks for valid cell"""
        return 0 <= row < 8 and 0 <= col < 8

    def init_board(self, asset):
        """Initialize board state"""
        self.grid = [[None for _ in range(self.cols)] for _ in range(self.rows)]
        self.black_pieces = []
        self.white_pieces = []

        for col in range(8):
            self.place_piece(Pawn("white-pawn", asset), 6, col)
            self.place_piece(Pawn("black-pawn", asset), 1, col)

        self.place_piece(Rook("white-rook", asset), 7, 0)
        self.place_piece(Rook("white-rook", asset), 7, 7)
        self.place_piece(Rook("black-rook", asset), 0, 0)
        self.place_piece(Rook("black-rook", asset), 0, 7)

        self.place_piece(Knight("white-knight", asset), 7, 1)
        self.place_piece(Knight("white-knight", asset), 7, 6)
        self.place_piece(Knight("black-knight", asset), 0, 1)
        self.place_piece(Knight("black-knight", asset), 0, 6)

        self.place_piece(Bishop("white-bishop", asset), 7, 2)
        self.place_piece(Bishop("white-bishop", asset), 7, 5)
        self.place_piece(Bishop("black-bishop", asset), 0, 2)
        self.place_piece(Bishop("black-bishop", asset), 0, 5)

        self.place_piece(Queen("white-queen", asset), 7, 3)
        self.place_piece(Queen("black-queen", asset), 0, 3)

        self.place_piece(King("white-king", asset), 7, 4)
        self.place_piece(King("black-king", asset), 0, 4)

        [x.get_valid_moves(self) for x in self.black_pieces]
        [x.get_valid_moves(self) for x in self.white_pieces]

    def update(self, piece=None, new_row=None, new_col=None):
        """Function to move pieces"""
        if piece is None or new_col is None or new_row is None:
            return
        if self.turn != piece.color:
            # not ur turn
            return
        
        piece.moved = True
        if isinstance(piece, Pawn):
            # special pawn capturing handle
            if abs(piece.row - new_row) == 2:
                piece.two_stepped = True
                target = self.move_piece(piece, new_row, new_col)
            else:
                old_row, old_col = piece.get_pos()
                target = self.move_piece(piece, new_row, new_col)
                if target is not None:
                    # if that new pos have someone then it's not en passant
                    target.ded = True
                    self.white_pieces.remove(target) if target.color else self.black_pieces.remove(target)
                    if isinstance(target, King):
                        self.game_end = True
                else:
                    if new_col != old_col:
                        # en passant eating
                        target = self.grid[old_row][new_col]
                        target.ded = True
                        if isinstance(target, King):
                            self.game_end = True
                        self.white_pieces.remove(target) if target.color else self.black_pieces.remove(target)
                        self.grid[piece.row][new_col] = None
                    # else just normal one block move

        elif isinstance(piece, King):
            # special handle for castling
            if abs(piece.col - new_col) > 1: #castle
                row = piece.row
                if new_col - piece.col > 0:
                    # castling king side
                    rook = self.grid[row][7]
                    self.grid[row][7] = None
                    self.grid[row][5] = rook
                    rook.col = 5
                    rook.row = row
                    rook.moved = True
                else:
                    # castling queen side
                    rook = self.grid[row][0]
                    # move rook to column 3
                    self.grid[row][0] = None
                    self.grid[row][3] = rook
                    rook.col = 3
                    rook.row = row
                    rook.moved = True
            else:
                target = self.move_piece(piece, new_row, new_col)
                if target is not None:
                    target.ded = True
                    self.white_pieces.remove(target) if target.color else self.black_pieces.remove(target)
                    if isinstance(target, King):
                        self.game_end = True
        else:
            # mark whoever on that cell as ded
            target = self.move_piece(piece, new_row, new_col)
            if target is not None:
                target.ded = True
                self.white_pieces.remove(target) if target.color else self.black_pieces.remove(target)
                if isinstance(target, King):
                    self.game_end = True
        
        #change turn
        self.turn = not self.turn

        # flush all two_stepped of those pawns and update all pieces move
        if self.turn:
            for piece in self.white_pieces:
                if isinstance(piece, Pawn):
                    piece.two_stepped = False
        else:
            for piece in self.black_pieces:
                if isinstance(piece, Pawn):
                    piece.two_stepped = False
        [x.get_valid_moves(self) for x in self.black_pieces]
        [x.get_valid_moves(self) for x in self.white_pieces]

    def draw(self, screen):
        """Draw the board and pieces."""
        if self.shown:
            # check if the king got checked

            tile_size = 80
            for row in range(self.rows):
                for col in range(self.cols):
                    color = TILE_COLORS[(row + col) % 2]
                    rect = pygame.Rect(col * tile_size, row * tile_size, tile_size, tile_size)
                    pygame.draw.rect(screen, color, rect)

                    if self.high_lights is not None and (row, col) in self.high_lights:
                        highlight_rect = pygame.Surface((tile_size, tile_size), pygame.SRCALPHA)
                        highlight_rect.fill((255, 255, 0, 100))  # semi-transparent yellow
                        screen.blit(highlight_rect, rect.topleft)
                    
                    piece = self.grid[row][col]
                    if piece:
                        # highlight the king being checkeed in red
                        if isinstance(piece, King) and piece.is_checked(self):
                            check_rect = pygame.Surface((tile_size, tile_size), pygame.SRCALPHA)
                            check_rect.fill((255, 0, 0, 120))  # semi-transparent red
                            screen.blit(check_rect, rect.topleft)

                        piece.draw(screen, rect)

class Piece:
    def __init__(self, color, point=1, asset=None):
        self.color = True if "white" in color else False
        self.row, self.col = None, None
        self.image = asset.get_sprite(color) if asset is not None else None
        self.point = point
        self.valid_moves = []
        self.raw_moves = []
        self.ded = False
        self.moved = False

    def draw(self, screen, rect):
        if self.image and not self.ded:
            img_rect = self.image.get_rect(center=rect.center)
            screen.blit(self.image, img_rect)

    def get_pos(self):
        return (self.row, self.col)
    
    def set_pos(self, pos):
        self.row, self.col = pos

    def get_raw_moves(self, board):
        """this function gets the raw possible movement of the piece"""
        pass

    def get_valid_moves(self, board):
        """update the valid moves of the piece"""
        self.valid_moves.clear()
        self.get_raw_moves(board)
        # trimming valid_moves
        self.confirm_valid_moves(board)

    def confirm_valid_moves(self, board):
        """
        This function's trimming the valid moves of the pieces according to the state of the king
        """
        # If the king is in checked
        trimmed_moves = []
        pieces = board.white_pieces if self.color else board.black_pieces
        king = next((p for p in pieces if isinstance(p, King)), None)

        for move in self.raw_moves:
            new_row, new_col = move

            # simulate the move
            original_row, original_col = self.row, self.col
            captured_piece = board.grid[new_row][new_col]

            board.grid[original_row][original_col] = None
            board.grid[new_row][new_col] = self
            self.row, self.col = new_row, new_col

            # recompute enemy moves
            enemies = board.black_pieces if self.color else board.white_pieces
            enemy_attacks = []
            for enemy in enemies:
                enemy.get_raw_moves(board)
                enemy_attacks.extend(enemy.raw_moves)

            # check if king is safe after this move
            if (king.row, king.col) not in enemy_attacks:
                trimmed_moves.append(move)

            # undo simulation
            self.row, self.col = original_row, original_col
            board.grid[original_row][original_col] = self
            board.grid[new_row][new_col] = captured_piece

        self.valid_moves = trimmed_moves

    def attacking(self, row, col):
        """checks if this piece is attacking that specific cell"""
        return (row, col) in self.raw_moves

class Pawn(Piece):
    def __init__(self, color, asset):
        super().__init__(color, point=1, asset=asset)
        self.two_stepped = False
        self.can_en_passant = False

    def get_raw_moves(self, board):
        self.raw_moves.clear()
        new_row = self.row - 1 if self.color else self.row + 1
        if board.can_move(new_row, self.col):
            if board.grid[new_row][self.col] is None:
                self.raw_moves.append((new_row, self.col))
            new_cols = [self.col - 1, self.col + 1]
            for new_col in new_cols:
                if board.can_move(new_row, new_col):
                    if board.grid[new_row][new_col] is not None and board.grid[new_row][new_col].color != self.color:
                        self.raw_moves.append((new_row, new_col))
        
        # special init move
        if not self.moved:
            new_row += -1 if self.color else 1
            if board.can_move(new_row, self.col) and board.grid[new_row][self.col] is None:
                self.raw_moves.append((new_row, self.col))
        
        # en_passant
        new_row = self.row - 1 if self.color else self.row + 1
        new_cols = [self.col + 1, self.col - 1]
        for col in new_cols:
            if board.can_move(new_row, col):
                if board.grid[self.row][col] is not None and board.grid[new_row][col] is None:
                    if isinstance(board.grid[self.row][col], Pawn) and board.grid[self.row][col].two_stepped:
                        self.raw_moves.append((new_row, col))

    def attacking(self, row, col):
        return col != self.col and (row, col) in self.raw_moves

class Rook(Piece):
    def __init__(self, color, asset):
        super().__init__(color, point=5, asset=asset)

    def get_raw_moves(self, board):
        self.raw_moves.clear()
        for dr, dc in [(1,0),(-1,0),(0,1),(0,-1)]:
            r, c = self.row, self.col
            while 0 <= r+dr < board.rows and 0 <= c+dc < board.cols:
                r += dr
                c += dc
                if board.grid[r][c] is None:
                    self.raw_moves.append((r, c))
                else:
                    if board.grid[r][c].color != self.color:
                        self.raw_moves.append((r, c))
                    break

class Knight(Piece):
    def __init__(self, color, asset):
        super().__init__(color, point=3, asset=asset)

    def get_raw_moves(self, board):
        self.raw_moves.clear()
        offsets = [(2,1),(2,-1),(-2,1),(-2,-1),(1,2),(1,-2),(-1,2),(-1,-2)]
        for dr, dc in offsets:
            r, c = self.row+dr, self.col+dc
            if 0 <= r < board.rows and 0 <= c < board.cols:
                if board.grid[r][c] is None or board.grid[r][c].color != self.color:
                    self.raw_moves.append((r,c))

class Bishop(Piece):
    def __init__(self, color, asset):
        super().__init__(color, point=3, asset=asset)

    def get_raw_moves(self, board):
        self.raw_moves.clear()
        for dr, dc in [(1,1),(1,-1),(-1,1),(-1,-1)]:
            r, c = self.row, self.col
            while 0 <= r+dr < board.rows and 0 <= c+dc < board.cols:
                r += dr
                c += dc
                if board.grid[r][c] is None:
                    self.raw_moves.append((r, c))
                else:
                    if board.grid[r][c].color != self.color:
                        self.raw_moves.append((r, c))
                    break

class Queen(Piece):
    def __init__(self, color, asset):
        super().__init__(color, point=9, asset=asset)

    def get_raw_moves(self, board):
        self.raw_moves.clear()
        # rook movements:
        for dr, dc in [(1,0),(-1,0),(0,1),(0,-1)]:
            r, c = self.row, self.col
            while 0 <= r+dr < board.rows and 0 <= c+dc < board.cols:
                r += dr
                c += dc
                if board.grid[r][c] is None:
                    self.raw_moves.append((r, c))
                else:
                    if board.grid[r][c].color != self.color:
                        self.raw_moves.append((r, c))
                    break
        
        #bishop movements:
        for dr, dc in [(1,1),(1,-1),(-1,1),(-1,-1)]:
            r, c = self.row, self.col
            while 0 <= r+dr < board.rows and 0 <= c+dc < board.cols:
                r += dr
                c += dc
                if board.grid[r][c] is None:
                    self.raw_moves.append((r, c))
                else:
                    if board.grid[r][c].color != self.color:
                        self.raw_moves.append((r, c))
                    break

class King(Piece):
    def __init__(self, color, asset):
        super().__init__(color, point=0, asset=asset)

    def is_safe_move(self, row, col, board):
        """check if that cell is safe to move in (supposed that cell is already a legit cell)"""
        enemies = board.black_pieces if self.color else board.white_pieces
        for enemy in enemies:
            if enemy.attacking(row, col):
                return False
        return True
    
    def is_checked(self, board):
        enemies = board.black_pieces if self.color else board.white_pieces
        for enemy in enemies:
            if enemy.attacking(self.row, self.col):
                return True
        return False

    def get_valid_moves(self, board):
        self.valid_moves.clear()
        # normal moves
        for dr in [-1,0,1]:
            for dc in [-1,0,1]:
                if dr == 0 and dc == 0:
                    continue
                r, c = self.row+dr, self.col+dc
                if board.can_move(r, c):
                    if board.grid[r][c] is None or board.grid[r][c].color != self.color:
                        # check if that cell is being attacked
                        if self.is_safe_move(r, c, board):
                            self.valid_moves.append((r, c))
        
        # castling
        if not self.moved and self.is_checked(board):
            row = self.row
            # kingside (right rook)
            rook = board.grid[row][7]
            if isinstance(rook, Rook) and not rook.moved and rook.color == self.color:
                if all(board.grid[row][c] is None for c in [5,6]):
                    if all(self.is_safe_move(row, c, board) for c in [4,5,6]):
                        self.valid_moves.append((row, 6))

            # queenside (left rook)
            rook = board.grid[row][0]
            if isinstance(rook, Rook) and not rook.moved and rook.color == self.color:
                if all(board.grid[row][c] is None for c in [1,2,3]):
                    if all(self.is_safe_move(row, c, board) for c in [2,3,4]):
                        self.valid_moves.append((row, 2))

#---------------------------------------------------
#                   GAME STUFFS
#---------------------------------------------------
class Assets:
    def __init__(self, directory):
        self.sprites = {}
        self.images = []
        if directory is not None:
            self.get_images(directory)
            with ThreadPoolExecutor() as executor:
                list(executor.map(self.load_sprites, self.images))

    def get_images(self, directory):
        try:
            for filename in os.listdir(directory):
                if filename.lower().endswith((".png")):
                    path = os.path.join(directory, filename)
                    self.images.append(path)
        except FileNotFoundError:
            print(f"Directory not found: {directory}")
        except PermissionError:
            print(f"Permission Error for {directory}")
        except Exception as e:
            print(f"Failed to get image: {e}")

    def load_sprites(self, image):
        try:
            sprite = pygame.image.load(image).convert_alpha()
            sprite = pygame.transform.scale(sprite, (TILE_SIZE, TILE_SIZE))
            key = os.path.splitext(os.path.basename(image))[0]
            self.sprites[key] = sprite
        except pygame.error as e:
            print(f"Failed to load {image}: {e}")

    def get_sprite(self, piece):
        return self.sprites[piece]

class Game:
    def __init__(self, screen_width, screen_height, sprites_dir=None):
        pygame.init()
        self.screen = pygame.display.set_mode((screen_width, screen_height))
        pygame.display.set_caption("Chess")
        self.clock = pygame.time.Clock()
        self.running = True
        self.asset =Assets(sprites_dir)
        self.display = True if sprites_dir is not None else False
        self.board = Board(self.display, self.asset)

    def restart(self):
        self.board.init_board()

    def draw(self):
        if self.display:
            self.board.draw(self.screen)
            if self.board.game_end:
                pass
            pygame.display.flip()
    
    def handle_click(self, mouse_pos):
        col = mouse_pos[0] // TILE_SIZE
        row = mouse_pos[1] // TILE_SIZE

        clicked_piece = self.board.grid[row][col]

        if clicked_piece:
            if clicked_piece.color == self.board.turn:
                self.board.chosen_piece = clicked_piece
                self.board.high_lights = clicked_piece.valid_moves
            else:
                if self.board.chosen_piece and (row, col) in self.board.chosen_piece.valid_moves:
                    self.board.update(self.board.chosen_piece, row, col)
                    self.board.chosen_piece = None
                else:
                    self.board.chosen_piece = None
                self.board.high_lights = None
        else:
            if self.board.chosen_piece and (row, col) in self.board.chosen_piece.valid_moves:
                self.board.update(self.board.chosen_piece, row, col)
                self.board.chosen_piece = None
            else:
                self.board.chosen_piece = None

            self.board.high_lights = None
    
    def play(self):
        """main game loop"""
        if self.display:
            while self.running:
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        self.running = False
                    elif event.type == pygame.MOUSEBUTTONDOWN:
                        self.handle_click(event.pos)
                
                self.draw()
                self.clock.tick(60)
        else:
            # preserve for runtest mode
            while self.running:
                self.update()

        pygame.quit()
        sys.exit()