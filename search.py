from receipt import Receipt

SHORT_WORD = 4
LONG_WORD = 8
MAX_EDITS = 2

def edit_distance(typed, word): # compute smallest number of edits to turn typed into the beginning of word
    m = len(typed)
    n = len(word)
    dp = [[0] * (n + 1) for _ in range(m + 1)] # matrix to store edit distances

    for j in range(n + 1): # initialize first row with values from 0 to n
        dp[0][j] = j

    for i in range(m + 1): # initialize first column with values from 0 to m
        dp[i][0] = i

    # fill dp[i][j] with the distance from typed[:i] to word[:j] using dynamic programming
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if typed[i - 1] == word[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] # characters match, so keep them
            else:
                dp[i][j] = 1 + min(dp[i][j - 1], dp[i - 1][j], dp[i - 1][j - 1]) # add 1 to the cheapest of inserting, deleting or replacing

    return min(dp[m])

def allowed_edits(typed): # assign how many edits are allowed based on word length (0 for a word shorter than 4 letters, up to 2 for words 8 letters and more)
    if len(typed) < SHORT_WORD:
        allowed_ = 0
    elif len(typed) < LONG_WORD:
        allowed_ = 1
    else: 
        allowed_ = MAX_EDITS

    return allowed_

def receipt_text(receipt: Receipt): # take one Receipt object combine product, merchant, category name into one string, so search can match any of these fields
    result = f"{receipt.product_name} {receipt.merchant_name} {receipt.category_name}" # 
    result = result.lower()

    return result

def close_match(typed_words, receipt): # decide whether receipt appears when searching
    text = receipt_text(receipt) # prepare text
    receipt_words = text.split() # split receipt text into words for each comparison

    for typed_word in typed_words:
        if typed_word in text: # if there is a match, skip
            continue
        allowed = allowed_edits(typed_word)

        found_close_word = False

        for receipt_word in receipt_words:
            if edit_distance(typed_word, receipt_word) <= allowed:
                found_close_word = True
                break # stop checking receipt words if one is within edit limit

        if not found_close_word: # if there is an unmatched typed word, do not provide receipt when searching
            return False

    return True # every word passed the checks

def passes_filters(receipt, filters, today): # return true if a receipt passes every filter
    # read chosen filter values
    chosen_merchant = filters["merchant"]
    chosen_category = filters["category"]
    chosen_warranty_status = filters["warranty_status"]
    chosen_return_status = filters["return_status"]
    chosen_date_from = filters["date_from"]
    chosen_date_until = filters["date_until"]

    warranty_status, return_status = receipt.status(today) # check the warranty/return status of the actual receipt

    # None means a filter is off, the if statements reject the receipt if it fails a filter
    if chosen_merchant != None and receipt.merchant_name != chosen_merchant:
        return False
    if chosen_category != None and receipt.category_name != chosen_category:
        return False
    if chosen_warranty_status != None and chosen_warranty_status != warranty_status:
        return False
    if chosen_return_status != None and chosen_return_status != return_status:
        return False
    if chosen_date_from != None and receipt.purchase_date < chosen_date_from:
        return False
    if chosen_date_until != None and receipt.purchase_date > chosen_date_until:
        return False
    
    return True