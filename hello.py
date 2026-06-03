count = 0
limit = 3
out = False
guess = ''
response = ''

while response != guess and count < limit:
    guess = input("Guess what is on my mind: ")
    count += 1
    response = input("What is on your mind?: ")

    if count == limit:
        out = True

if out:
    print("Now, your guess is over")

else:
    print("You are a smart ass")