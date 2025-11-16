import hashlib
from tools import *

class SearchEngine:
    def __init__(self):
        self.m_board = None
        self.m_chess_type = None
        self.m_alphabeta_depth = 0
        self.m_total_nodes = 0
        self.m_total_prunes = 0
        self.transposition_table = {}

    # ------------------ setup ------------------
    def before_search(self, board, color, alphabeta_depth):
        self.m_board = [row[:] for row in board]
        self.m_chess_type = color
        self.m_alphabeta_depth = alphabeta_depth
        self.m_total_nodes = 0
        self.m_total_prunes = 0
        self.transposition_table = {}

    def hash_board(self, side_to_move):
        # Hash de tablero + color que mueve (para no mezclar entradas)
        s = str(self.m_board) + '|' + str(side_to_move)
        return hashlib.sha256(s.encode()).hexdigest()


    def alpha_beta_search(self, depth, alpha, beta, ourColor, bestMove, preMove):
        self.m_total_nodes += 1

        # Opening: If the board is empty, play the center twice
        if self.check_first_move():
            bestMove.positions[0].x = 10; bestMove.positions[0].y = 10
            bestMove.positions[1].x = 10; bestMove.positions[1].y = 10
            bestMove.score = 0
            return 0

        # Terminal for the last move
        if is_win_by_premove(self.m_board, preMove):
            ganador = self.m_board[preMove.positions[0].x][preMove.positions[0].y]

            self._print_winner(ganador)

            return Defines.MAXINT if ganador == self.m_chess_type else Defines.MININT

        # TT
        key = self.hash_board(ourColor)
        if key in self.transposition_table and self.transposition_table[key]['depth'] >= depth:
            return self.transposition_table[key]['score']

        # Generate Pairs (Partial Season 3)
        moves = self._pairs_from_topK(ourColor, K=12, pair_cap=80)
        if not moves:
            bestMove.score = 0
            return 0

        # Root loop with alpha-beta pruning
        mejor_score = Defines.MININT
        mejor = None
        for mv in moves:
            make_move(self.m_board, mv, ourColor)
            val = - self._ab_inner(depth - 1, -beta, -alpha, ourColor ^ 3, mv)
            unmake_move(self.m_board, mv)

            if val > mejor_score:
                mejor_score = val
                mejor = mv

            alpha = max(alpha, mejor_score)
            if alpha >= beta:
                self.m_total_prunes += 1
                break

        self.transposition_table[key] = {'score': mejor_score, 'depth': depth}

        if mejor:
            bestMove.positions[0] = mejor.positions[0]
            bestMove.positions[1] = mejor.positions[1]
            bestMove.score = mejor_score
        return mejor_score

    def _print_winner(self, winner_color):
        if winner_color == Defines.BLACK:
            print("Black wins!")
        elif winner_color == Defines.WHITE:
            print("White wins!")
        else:
            print("Unknown winner color:", winner_color)

    def _is_immediate_win_move(self, side_to_move, move):

        make_move(self.m_board, move, side_to_move)
        won = is_win_by_premove(self.m_board, move)
        unmake_move(self.m_board, move)
        return won



    def _ab_inner(self, depth, alpha, beta, side, preMove):
        self.m_total_nodes += 1

        if preMove and is_win_by_premove(self.m_board, preMove):
            ganador = self.m_board[preMove.positions[0].x][preMove.positions[0].y]
            return Defines.MAXINT if ganador == self.m_chess_type else Defines.MININT
        if depth == 0:
            return self._leaf_eval_safe(preMove, side)

        key = self.hash_board(side)
        ent = self.transposition_table.get(key)
        if ent and ent['depth'] >= depth:
            return ent['score']

        moves = self._pairs_from_topK(side, K=12, pair_cap=80)
        if not moves:
            return 0

        best = Defines.MININT
        for mv in moves:
            make_move(self.m_board, mv, side)
            val = - self._ab_inner(depth - 1, -beta, -alpha, side ^ 3, mv)
            unmake_move(self.m_board, mv)
            
            #print("va", val)
            if val > best:
                best = val

            #print("alpha", alpha)
            alpha = max(alpha, best)
            if alpha >= beta:
                self.m_total_prunes += 1
                break

        self.transposition_table[key] = {'score': best, 'depth': depth}
        return best

    """def minmax(self, depth, side_to_move, preMove, isMax):
        # Terminal
        if preMove and is_win_by_premove(self.m_board, preMove):
            ganador = self.m_board[preMove.positions[0].x][preMove.positions[0].y]
            return Defines.MAXINT if ganador == self.m_chess_type else Defines.MININT
        if depth == 0:
            return self._leaf_eval_safe(preMove, side_to_move)

        moves = self._pairs_from_topK(side_to_move, K=8, pair_cap=24)
        if not moves:
            return 0

        if isMax:
            best = Defines.MININT
            for mv in moves:
                make_move(self.m_board, mv, side_to_move)
                val = self.minmax(depth-1, side_to_move ^ 3, mv, False)
                unmake_move(self.m_board, mv)
                best = max(best, val)
            return best
        else:
            best = Defines.MAXINT
            for mv in moves:
                make_move(self.m_board, mv, side_to_move)
                val = self.minmax(depth-1, side_to_move ^ 3, mv, True)
                unmake_move(self.m_board, mv)
                best = min(best, val)
            return best"""


    def _frontier_all(self, radius=2):
        piedras = []
        for i in range(1, len(self.m_board)-1):
            for j in range(1, len(self.m_board[i])-1):
                if self.m_board[i][j] != Defines.NOSTONE:
                    piedras.append((i, j))
        if not piedras:
            return [(10, 10)]
        cand = set()
        for x, y in piedras:
            for dx in range(-radius, radius+1):
                for dy in range(-radius, radius+1):
                    if dx == 0 and dy == 0:
                        continue
                    nx, ny = x+dx, y+dy
                    if isValidPos(nx, ny) and self.m_board[nx][ny] == Defines.NOSTONE:
                        cand.add((nx, ny))
        return list(cand)

    """def _score_single(self, x, y, color):
        # Single-stone probe
        old = self.m_board[x][y]
        self.m_board[x][y] = color
        s_our = self.evaluate_position(color, StonePosition(x, y))
        self.m_board[x][y] = color ^ 3
        s_opp = self.evaluate_position(color ^ 3, StonePosition(x, y))
        self.m_board[x][y] = old
        # offensive + a little defensive
        return s_our * 1.2 + s_opp"""
    
    def _score_single(self, x, y, color):
        old = self.m_board[x][y]
        self.m_board[x][y] = color

        fake_move = StoneMove([StonePosition(x, y), StonePosition(0, 0)])
        if is_win_by_premove(self.m_board, fake_move):
            self.m_board[x][y] = old
            return 1e12  

        s_our = self.evaluate_position(color, StonePosition(x, y))

        self.m_board[x][y] = color ^ 3
        s_opp = self.evaluate_position(color ^ 3, StonePosition(x, y))

        self.m_board[x][y] = old
        return s_our * 1.2 + s_opp


    def _pairs_from_topK(self, side_to_move, K=10, pair_cap=60):
        singles = self._frontier_all()
        if not singles:
            singles = [(10, 10)]

        """n = len(singles)
        for i in range(n):
            for j in range(i + 1, n):
                mv = StoneMove([StonePosition(*singles[i]),
                                StonePosition(*singles[j])])
                if self._is_immediate_win_move(side_to_move, mv):
                    return [mv]"""
                
        # Sort by local rating and proximity to the center
        singles.sort(key=lambda p: (-self._score_single(p[0], p[1], side_to_move),
                                    abs(p[0]-10)+abs(p[1]-10)))
        singles = singles[:max(2, min(K, len(singles)))]

        out = []
        for i in range(len(singles)):
            for j in range(i+1, len(singles)):
                m = StoneMove([StonePosition(*singles[i]), StonePosition(*singles[j])])
                out.append(m)
                if len(out) >= pair_cap:
                    return out
        return out


    def count_in_direction(self, x, y, dx, dy, ourColor):
        count, open_ends = 0, 0

        while isValidPos(x, y) and self.m_board[x][y] == ourColor:
            count += 1
            x += dx
            y += dy
            #print("ourColor", ourColor)
        
        if isValidPos(x, y) and self.m_board[x][y] == Defines.NOSTONE:
            open_ends += 1
        return count, open_ends

    def agrupated(self, x, y, dx, dy, ourColor):
        c1, o1 = self.count_in_direction(x + dx, y + dy, dx, dy, ourColor)
        c2, o2 = self.count_in_direction(x - dx, y - dy, -dx, -dy, ourColor)
        return c1 + c2, o1 + o2

    def evaluate_position(self, ourColor, preMove):
        BONUS_BUSY_POSITION = [0, 1, 10, 50, 200, 500]
        BONUS_BLOCK_ENEMY = 350
        BONUS_CENTER = 10
        BONUS_ATTACK = 400

        x, y = preMove.x, preMove.y
        total = 0
        dirs = [(1,0),(0,1),(1,1),(-1,1),(1,-1),(-1,-1),(-1,0),(0,-1)]

        for dx, dy in dirs:
            our_cnt, our_open = self.agrupated(x, y, dx, dy, ourColor)
            en_cnt, en_open = self.agrupated(x, y, dx, dy, ourColor ^ 3)

            #stones_our = our_cnt + 1
            #stones_en  = en_cnt  + 1
            stones_our = our_cnt
            stones_en  = en_cnt

            if stones_our >= 6: 
                return float('inf')
            if stones_en  >= 6: 
                return float('-inf')

            # use stones_our / stones_en for scoring, not raw our_cnt
            total += BONUS_BUSY_POSITION[min(stones_our, 5)] * our_open

            if stones_our > 3 and our_open > 0:
                total += BONUS_ATTACK * (stones_our - 3)
            elif stones_en > 3 and en_open > 0:
                total += BONUS_BLOCK_ENEMY * (stones_en - 3)

        dist = ((x - 9)**2 + (y - 9)**2) ** 0.5
        total += BONUS_CENTER / (1 + dist)
        return total


    def _leaf_eval_safe(self, preMove, side_to_move):
        if not preMove:
            return 0
        score = 0
        for p in preMove.positions:
            if p.x or p.y:
                stone_color = self.m_board[p.x][p.y]
                #print("stone_color", stone_color)
                val = self.evaluate_position(stone_color, p)
                if val == float('inf') or val == float('-inf'):
                    # convertir a los límites del motor
                    return Defines.MAXINT if val > 0 else Defines.MININT
                score += val
        
        return score


    def check_first_move(self):
        for i in range(1, len(self.m_board)-1):
            for j in range(1, len(self.m_board[i])-1):
                if self.m_board[i][j] != Defines.NOSTONE:
                    return False
        return True

    def find_possible_move(self, preMove):
        for i in range(1, len(self.m_board)-1):
            for j in range(1, len(self.m_board[i])-1):
                if self.m_board[i][j] == Defines.NOSTONE:
                    return (i, j)
        return (-1, -1)

def flush_output():
    import sys
    sys.stdout.flush()
