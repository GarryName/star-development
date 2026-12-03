use "modules/dealer.st" as dealer
use math as math
use random as random
use text as text
use json as json
use files as files
use time as clock
use collections as collections
use console as console
remember save_path as "blackjack_stats.json"
remember stats as {rounds: 0, wins: 0, losses: 0, pushes: 0, balance: 100, recent: []}
try
    if files.exists(save_path)
        set stats to json.parse(files.read(save_path))
    end
handle error as load_problem
    show "Could not load saved stats: ${load_problem.message}"
    show "Starting a fresh game."
    set stats to {rounds: 0, wins: 0, losses: 0, pushes: 0, balance: 100, recent: []}
end
show "=================================="
show "       STAR TABLE BLACKJACK"
show "=================================="
show "Blackjack pays 3:2. Dealer stands on 17."
show "Starting balance: ${stats.balance}"
remember keep_playing as true
repeat while keep_playing AND stats.balance is greater than 0
    show ""
    show "Balance: ${stats.balance} | Wins: ${stats.wins} | Losses: ${stats.losses} | Pushes: ${stats.pushes}"
    remember wager as 10
    try
        remember requested_wager as json.parse(console.ask("Bet amount (default 10): "))
        if requested_wager is less than or equal to 0 OR requested_wager is greater than stats.balance
            show "Bet must be positive and no greater than your balance. Using 10."
        otherwise
            set wager to requested_wager
        end
    handle error as wager_problem
        show "Invalid bet (${wager_problem.message}); using 10."
    end
    remember deck as random.shuffle(dealer.create_deck())
    remember player_hand as [dealer.draw_card(deck), dealer.draw_card(deck)]
    remember dealer_hand as [dealer.draw_card(deck), dealer.draw_card(deck)]
    remember natural_blackjack as dealer.hand_value(player_hand) is equal to 21
    show "Round started ${clock.date()} ${clock.current_time()}"
    show "Your hand: ${dealer.hand_text(player_hand)}"
    show "Your total: ${dealer.hand_value(player_hand)}"
    show "Dealer: ${dealer.hand_text(dealer_hand, true)}"
    remember player_turn as not natural_blackjack
    repeat while player_turn AND dealer.hand_value(player_hand) is less than 21
        remember choice as text.lowercase(console.ask("Hit or stand? [h/s]: "))
        if choice is equal to "h"
            add dealer.draw_card(deck) to player_hand
            show "Your hand: ${dealer.hand_text(player_hand)}"
            show "Your total: ${dealer.hand_value(player_hand)}"
        otherwise
            if choice is equal to "s"
                set player_turn to false
            otherwise
                show "Please enter h to hit or s to stand."
            end
        end
    end
    if dealer.hand_value(player_hand) is less than or equal to 21
        repeat while dealer.hand_value(dealer_hand) is less than 17
            add dealer.draw_card(deck) to dealer_hand
        end
    end
    remember player_total as dealer.hand_value(player_hand)
    remember dealer_total as dealer.hand_value(dealer_hand)
    remember dealer_blackjack as dealer_total is equal to 21 AND text.length(dealer_hand) is equal to 2
    show "Your final hand: ${dealer.hand_text(player_hand)} (${player_total})"
    show "Dealer's hand: ${dealer.hand_text(dealer_hand)} (${dealer_total})"
    change stats.rounds to stats.rounds + 1
    if player_total is greater than 21
        show "Bust. Dealer wins this round."
        change stats.losses to stats.losses + 1
        change stats.balance to stats.balance + -wager
        add "loss" to stats.recent
    otherwise
        if dealer_total is greater than 21 OR player_total is greater than dealer_total OR natural_blackjack AND not dealer_blackjack
            if natural_blackjack
                show "Blackjack! You win 3:2."
                change stats.balance to stats.balance + wager * 1.5
            otherwise
                show "You win!"
                change stats.balance to stats.balance + wager
            end
            change stats.wins to stats.wins + 1
            add "win" to stats.recent
        otherwise
            if player_total is equal to dealer_total
                show "Push. Your bet is returned."
                change stats.pushes to stats.pushes + 1
                add "push" to stats.recent
            otherwise
                show "Dealer wins this round."
                change stats.losses to stats.losses + 1
                change stats.balance to stats.balance + -wager
                add "loss" to stats.recent
            end
        end
    end
    if text.length(stats.recent) is greater than 10
        remove stats.recent[0] from stats.recent
    end
    try
        do files.write(save_path, json.encode(stats))
    handle error as save_problem
        show "Could not save your stats: ${save_problem.message}"
    end
    if stats.balance is greater than 0
        remember again as text.lowercase(console.ask("Play another round? [y/n]: "))
        if again is equal to "y"
            set keep_playing to true
        otherwise
            set keep_playing to false
        end
    otherwise
        show "Your balance is empty. Game over!"
        set keep_playing to false
    end
end
remember sorted_results as collections.sort(stats.recent)
remember separator as ", "
show ""
show "Session summary: ${stats.rounds} rounds, ${stats.wins} wins, ${stats.losses} losses, ${stats.pushes} pushes."
show "Recent outcomes (sorted): ${text.join(separator, sorted_results)}"
show "Final balance: ${math.round(stats.balance, 2)}"
