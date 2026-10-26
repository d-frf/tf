
# Parte 0

## 1. A client sends write(x, 5) to a single server, which crashes at some moment. List the possible outcomes from the client’s point of view. Can the client always tell which one happened?

### Reply
    Lose request or response messages, server failing before writing or during writing or after writing.

## 2. Complete the sentence: “The key-value store works correctly if . . . ”

### Reply
    Every operation happens as if they occurred in sequential order that respects real-time ordering.

## 3. We now run three copies of the server. Which problems of question 1 go away? Which new problems appear?

### Reply
    The problems may not go away, but happen in reduced probability. However, with this solution, synchronization problems appear.
