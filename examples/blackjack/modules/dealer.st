use text as text
remember suits as ["hearts", "diamonds", "clubs", "spades"]
remember ranks as [{name: "A", value: 11, ace: true}, {name: "2", value: 2, ace: false}, {name: "3", value: 3, ace: false}, {name: "4", value: 4, ace: false}, {name: "5", value: 5, ace: false}, {name: "6", value: 6, ace: false}, {name: "7", value: 7, ace: false}, {name: "8", value: 8, ace: false}, {name: "9", value: 9, ace: false}, {name: "10", value: 10, ace: false}, {name: "J", value: 10, ace: false}, {name: "Q", value: 10, ace: false}, {name: "K", value: 10, ace: false}]
create action create_deck()
    remember deck as []
    repeat for each rank in ranks
        repeat for each suit in suits
            add {rank: rank.name, suit: suit, value: rank.value, ace: rank.ace} to deck
        end
    end
    return deck
end
create action draw_card(deck)
    if text.length(deck) is equal to 0
        return
    end
    remember card as deck[0]
    remove card from deck
    return card
end
create action hand_value(hand)
    remember total as 0
    remember soft_aces as 0
    repeat for each card in hand
        change total by card.value
        if card.ace
            change soft_aces by 1
        end
    end
    repeat while total is greater than 21 AND soft_aces is greater than 0
        change total by -10
        change soft_aces by -1
    end
    return total
end
create action hand_text(hand, hide_first as false)
    remember result as ""
    remember first_card as true
    repeat for each card in hand
        if hide_first AND first_card
            change result to result + "[hidden]"
        otherwise
            change result to result + "${card.rank} of ${text.uppercase(card.suit)}"
        end
        set first_card to false
        change result to result + "  "
    end
    return result
end
