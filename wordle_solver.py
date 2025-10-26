import pygame
from collections import defaultdict, Counter
import sys 

pygame.init()

# Constants 

WORD_LEN = 5
MAX_TRIES = 8
BOX_W, BOX_H = 50, 50
SPACING = 10

WHITE = (255, 255, 255)
GRAY = (211, 211, 211)
BLACK = (0, 0, 0)
SUGGEST_COLOR = (150, 200, 255)

# Load Words

def load_words(filename):
    words = {}
    with open(filename, "r") as f:
        for line in f:
            w = line.strip()
            if len(w)==WORD_LEN:
                words[w] = Counter(w)
    return words
words_dict = load_words("words.txt")

# Reset

def reset_state():
    greens = defaultdict(set)
    yellows = defaultdict(set)
    grays_letters = set()
    gray_positions = defaultdict(set)
    guesses = []
    current_guess = ""
    colors = [["gray"for _ in range(WORD_LEN)] for _ in range(MAX_TRIES)]
    feedback_mode = False
    suggestion = None
    err_msg = ""
    err_time = 0
    return greens, yellows, grays_letters, gray_positions, guesses, current_guess, colors, feedback_mode, suggestion, err_msg, err_time
greens, yellows, grays_letters, gray_positions, guesses, current_guess, colors, feedback_mode, suggestion, err_msg, err_time = reset_state()

# Validation

def is_valid_candidate(candidate):
    for row_idx, guess in enumerate(guesses):
        for i in range(WORD_LEN):
            col_color = colors[row_idx][i]
            ch = guess[i]
            if col_color=="green" and candidate[i]!=ch:
                return False
            elif col_color == "yellow" and candidate[i]==ch:
                return False
            
    min_required = defaultdict(int)
    max_allowed = defaultdict(lambda: float("inf"))
    for row_idx, guess in enumerate(guesses):
        row_gy = defaultdict(int)
        row_gray = defaultdict(int)
        for i, ch in enumerate(guess):
            col_color = colors[row_idx][i]
            if col_color in ("green", "yellow"):
                row_gy[ch]+=1
            elif col_color == "gray":
                row_gray[ch]+=1
        for ch, cnt in row_gy.items():
                min_required[ch] = max(cnt, min_required[ch])
        for ch in set(guess):
            if row_gray.get(ch, 0)>0:
                candidate_cap = row_gy.get(ch, 0)
                max_allowed[ch] = min(max_allowed[ch], candidate_cap)
    for row_idx, guess in enumerate(guesses):
        for i, ch in enumerate(guess):
            if colors[row_idx][i] == "gray" and candidate[i] == ch:
                return False
    wc = words_dict[candidate]
    for ch, req in min_required.items():
        if wc[ch] < req:
            return False
    for ch, cap in max_allowed.items():
        if cap!=float("inf") and wc[ch] > cap:
            return False
    return True

# Candidate

def get_candidates():
    return [w for w in words_dict if is_valid_candidate(w)] 

# Pygame

font = pygame.font.Font(None, 28)
screen = pygame.display.set_mode((620, 720))
pygame.display.set_caption("Wordle Solver")

grid_w = WORD_LEN * BOX_W + (WORD_LEN-1) * SPACING
grid_h = WORD_LEN * BOX_H + (MAX_TRIES-1) * SPACING
offset_x = (screen.get_width() - grid_w) // 2
offset_y = (screen.get_height() - grid_h) // 2 + 30

# Reset Game

def reset_game():
    global greens, yellows, grays_letters, gray_positions
    global guesses, current_guess, colors
    global feedback_mode, suggestion, err_msg, err_time
    
    greens = defaultdict(set)
    yellows = defaultdict(set)
    grays_letters = set()
    gray_positions = defaultdict(set)
    guesses = []
    current_guess = ""
    colors = [["gray" for _ in range(WORD_LEN)] for _ in range(MAX_TRIES)]
    feedback_mode = False
    suggestion = None
    err_msg = ""
    err_time = 0
    
# Handling inputs

def handle_typing(e):
    global current_guess, guesses, err_msg, err_time, feedback_mode
    if e.key == pygame.K_RETURN:
        if len(current_guess)!=WORD_LEN:
            err_msg = "Not correct length"
            err_time = pygame.time.get_ticks()
        elif current_guess not in words_dict:
            err_msg = "Not in word list"
            err_time = pygame.time.get_ticks()
        else:
            guesses.append(current_guess)
            current_guess = ""
            err_msg = ""
            feedback_mode = True
    elif e.key == pygame.K_BACKSPACE:
        current_guess = current_guess[:-1]
    else:
        if len(current_guess)<WORD_LEN and e.unicode.isalpha():
            current_guess+=e.unicode.lower()

def apply_feedback(row):
    word = guesses[row]
    for col, color in enumerate(colors[row]):
        ch = word[col]
        if color == "green":
            greens[ch].add(col)
        elif color == "yellow":
            yellows[ch].add(col)
        elif color == "gray":
            gray_positions[ch].add(col)
            
def handle_feedback_keys(e):
    global feedback_mode, suggestion, current_guess
    if e.key == pygame.K_RETURN:
        row = len(guesses)-1
        apply_feedback(row)
        feedback_mode = False
        cands = get_candidates()
        if len(cands)==1:
            suggestion = cands[0]
            res = draw_popup("The word is " + suggestion.upper(), ask_restart = True)
            return res
        elif len(cands) == 0:
            res = draw_popup("No words remain", ask_restart = True)
            return res
        else:
            suggestion = cands[0]
            current_guess = suggestion
        
def draw_popup(msg, ask_restart = False):
    popup = pygame.Rect(80, 220, 460, 140)
    pygame.draw.rect(screen, (255, 255, 200), popup)
    pygame.draw.rect(screen, BLACK, popup, 2)
    surf = font.render(msg, True, BLACK)
    screen.blit(surf, surf.get_rect(center = (popup.centerx, popup.centery-20)))
    if ask_restart:
        sub = font.render("Press Y to restart or N to quit", True, BLACK)
        screen.blit(sub, sub.get_rect(center = (popup.centerx, popup.centery)))
        pygame.display.update()
        waiting = True
        while waiting:
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                elif e.type == pygame.KEYDOWN:
                    if e.key == pygame.K_y:
                        reset_game()
                        waiting = False
                        return "restart"
                    elif e.key == pygame.K_n:
                        pygame.quit()
                        sys.exit()
    else:
        pygame.display.update()
        pygame.time.wait(1600)
        
def handle_mouse(pos):
    row = len(guesses) -1 
    if row<0 or row>=MAX_TRIES:
        return
    for col in range(WORD_LEN):
        x = offset_x + col * (BOX_W + SPACING)
        y = offset_y + row * (BOX_H + SPACING)
        rect = pygame.Rect(x, y, BOX_W, BOX_H)
        if rect.collidepoint(pos):
            if colors[row][col] == "gray":
                colors[row][col] = "yellow"
            elif colors[row][col] == "yellow":
                colors[row][col] = "green"
            else:
                colors[row][col] = "gray"

def draw_error():
    global err_msg
    if err_msg and pygame.time.get_ticks() - err_time<2000:
        surf = font.render(err_msg, True, BLACK)
        rect = surf.get_rect(center = (screen.get_width()//2, offset_y + grid_h + 40))
        screen.blit(surf, rect)
    else:
        err_msg = ""

def draw_instructions():
    text = "Click boxes to set colors, then press Enter" if feedback_mode else "Type a word and press Enter"
    surf = font.render(text, True, BLACK)
    rect = surf.get_rect(center=(screen.get_width()//2, offset_y - 20)) 
    screen.blit(surf, rect)

def draw_grid():
    for row in range(MAX_TRIES):
        for col in range(WORD_LEN):
            x = offset_x + col * (BOX_W + SPACING)
            y = offset_y + row * (BOX_H + SPACING)
            rect = pygame.Rect(x, y, BOX_W, BOX_H)
            fill = WHITE
            if colors[row][col] == "gray":
                fill = (128,128,128)
            elif colors[row][col] == "yellow":
                fill = (255,255,0)
            elif colors[row][col] == "green":
                fill = (0,200,0)
                
            if row == len(guesses) and suggestion and not feedback_mode:
                fill = SUGGEST_COLOR
            pygame.draw.rect(screen, fill, rect)
            pygame.draw.rect(screen, BLACK, rect, 2)
            if row < len(guesses):
                surf = font.render(guesses[row][col].upper(), True, BLACK)
                screen.blit(surf, surf.get_rect(center=rect.center))
            elif row == len(guesses):
                if col<len(current_guess):
                    surf = font.render(current_guess[col].upper(), True, BLACK)
                    screen.blit(surf, surf.get_rect(center=rect.center))
                    
def main():
    global run 
    run = True
    while run:
        screen.fill(GRAY)
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            elif e.type == pygame.KEYDOWN:
                if feedback_mode:
                    result = handle_feedback_keys(e)
                else:
                    handle_typing(e)
                    
            elif e.type == pygame.MOUSEBUTTONDOWN and feedback_mode:
                handle_mouse(e.pos)
        draw_instructions()
        draw_error()
        draw_grid()
        pygame.display.update()

main()