def edit_distance(typed, word): # find levenshtein distance
    m = len(typed)
    n = len(word)
    dp = [[0] * (n + 1) for _ in range(m + 1)] # matrix to store edit distances

    for j in range(n + 1): # initialize first row with values from 0 to n
        dp[0][j] = j

    for i in range(m + 1): # initialize first column with values from 0 to m
        dp[i][0] = i

    # fill dp[i][j] with the distance from typed[:i] to word[:j]
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if typed[i - 1] == word[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] # characters match, so keep them
            else:
                dp[i][j] = 1 + min(dp[i][j - 1], dp[i - 1][j], dp[i - 1][j - 1]) # add 1 to the cheapest of inserting, deleting or replacing

    return min(dp[m])