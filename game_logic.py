'''
SakuraJack - game logic (the "model").
Holds the deck, both hands, the round state and the scoreboard. No PyQt code here,
so the rules can be tested and changed without touching the interface.
'''

import random

RANKS = ["A"] + [str(n) for n in range(2, 11)] + ["J", "Q", "K"]
SUITS = ["♠", "♥", "♦", "♣"]
DEALER_STANDS_ON = 17      # dealer hits below this total, stands on it or above (brief)
BLACKJACK = 21


class Game21:
    '''One game of 21 between the player and the dealer.
        deck              list of 52 card strings, shuffled each round, e.g. "A♠", "10♥"
        deck_position     index of the next card to deal (cards are never removed)
        player_hand       list of card strings held by the player
        dealer_hand       list of card strings; dealer_hand[0] is face down until revealed
        dealer_hidden_revealed   False while the dealer's first card is hidden
        round_over        True once the result has been decided and recorded
        stats             scoreboard kept across rounds: {"win": n, "lose": n, "push": n}'''

    def __init__(self):
        '''Creates an empty scoreboard and starts the first round.'''
        self.stats = {"win": 0, "lose": 0, "push": 0}
        self.new_round()

    # ---- round management ----
    def new_round(self):
        '''Fresh shuffled deck, empty hands, dealer card hidden again.'''
        self.deck = self.create_deck()
        random.shuffle(self.deck)
        self.deck_position = 0
        self.player_hand = []
        self.dealer_hand = []
        self.dealer_hidden_revealed = False
        self.round_over = False

    def deal_initial_cards(self):
        '''Two cards each, dealt alternately as at a real table: player, dealer, player, dealer.'''
        self.player_hand = [self.draw_card()]
        self.dealer_hand = [self.draw_card()]
        self.player_hand.append(self.draw_card())
        self.dealer_hand.append(self.draw_card())

    # ---- deck ----
    def create_deck(self):
        '''Standard 52-card deck as text, e.g. "A♠", "10♥", "K♦". :return: list of str'''
        return [f"{rank}{suit}" for rank in RANKS for suit in SUITS]

    def draw_card(self):
        '''Returns the next card of the shuffled deck and moves the pointer on. :return: str'''
        card = self.deck[self.deck_position]
        self.deck_position += 1
        return card

    # ---- scoring ----
    def card_value(self, card):
        '''Value of one card: 2-10 face value, J/Q/K = 10, Ace = 11 (lowered later if needed).
        :param card: card string, e.g. "Q♣"   :return: int'''
        rank = card[:-1]                       # everything except the suit symbol
        if rank in ("J", "Q", "K"):
            return 10
        if rank == "A":
            return 11
        return int(rank)

    def hand_total(self, hand):
        '''Best total for a hand: Aces count 11, then drop to 1 one at a time while the hand is over 21.
        :param hand: list of card strings   :return: int'''
        total = sum(self.card_value(card) for card in hand)
        aces = sum(1 for card in hand if card[:-1] == "A")
        while total > BLACKJACK and aces:
            total -= 10
            aces -= 1
        return total

    def is_soft(self, hand):
        '''True when an Ace is still counted as 11 (shown to the player as "soft").
        :param hand: list of card strings'''
        hard_total = sum(1 if card[:-1] == "A" else self.card_value(card) for card in hand)
        return any(card[:-1] == "A" for card in hand) and hard_total + 10 == self.hand_total(hand)

    # ---- player ----
    def player_hit(self):
        '''Adds one card to the player's hand. :return: the new card, so the UI can show it'''
        card = self.draw_card()
        self.player_hand.append(card)
        return card

    def player_total(self):
        '''Player's best total. :return: int'''
        return self.hand_total(self.player_hand)

    def player_bust(self):
        '''True if the player is over 21.'''
        return self.player_total() > BLACKJACK

    # ---- dealer ----
    def reveal_dealer_card(self):
        '''Turns the dealer's hidden card face up (called when the player stands or busts).'''
        self.dealer_hidden_revealed = True

    def dealer_total(self):
        '''Dealer's best total of the whole hand. :return: int'''
        return self.hand_total(self.dealer_hand)

    def dealer_visible_total(self):
        '''Total of the dealer cards the player can see (first card hidden until reveal). :return: int'''
        if self.dealer_hidden_revealed:
            return self.dealer_total()
        return self.hand_total(self.dealer_hand[1:])

    def play_dealer_turn(self):
        '''Dealer hits while below 17 and stands on 17 or more (Aces counted optimally).
        Nothing is drawn if the player has already bust.
        :return: list of the cards drawn, so the UI can show them one by one'''
        drawn = []
        if self.player_bust():
            return drawn
        while self.dealer_total() < DEALER_STANDS_ON:
            card = self.draw_card()
            self.dealer_hand.append(card)
            drawn.append(card)
        return drawn

    # ---- result ----
    def outcome(self):
        '''Result from the player's side. :return: "win", "lose" or "push"'''
        player, dealer = self.player_total(), self.dealer_total()
        if player > BLACKJACK:
            return "lose"
        if dealer > BLACKJACK or player > dealer:
            return "win"
        if player < dealer:
            return "lose"
        return "push"

    def decide_winner(self):
        '''Text describing the outcome of the round. :return: str'''
        player, dealer = self.player_total(), self.dealer_total()
        if player > BLACKJACK:
            return "You bust. Dealer wins!"
        if dealer > BLACKJACK:
            return "Dealer busts. You win!"
        if player > dealer:
            return f"{player} beats {dealer}. You win!"
        if player < dealer:
            return f"{dealer} beats {player}. Dealer wins!"
        return f"Both on {player}. Push (tie)."

    def finish_round(self):
        '''Ends the round once: reveals the dealer card and adds the result to the scoreboard.
        :return: (outcome, message)'''
        self.reveal_dealer_card()
        result = self.outcome()
        if not self.round_over:
            self.stats[result] += 1
            self.round_over = True
        return result, self.decide_winner()

    # ---- additional feature: statistics ----
    def rounds_played(self):
        '''Number of finished rounds. :return: int'''
        return sum(self.stats.values())

    def win_rate(self):
        '''Percentage of rounds won (0 before any round). :return: int'''
        played = self.rounds_played()
        return round(100 * self.stats["win"] / played) if played else 0

    def reset_stats(self):
        '''Sets the scoreboard back to zero.'''
        self.stats = {"win": 0, "lose": 0, "push": 0}
