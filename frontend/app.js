let selectedBookId = null;
const booksEl = document.getElementById("books");
const messageEl = document.getElementById("message");

async function loadBooks() {
  const term = document.getElementById("search").value.trim();
  try {
    const response = await fetch(`/api/books?search=${encodeURIComponent(term)}`);
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Could not load books");
    booksEl.replaceChildren();
    result.data.forEach(book => {
      const card = document.createElement("article");
      card.className = "card";
      const title = document.createElement("h3"); title.textContent = book.title;
      const author = document.createElement("p"); author.className = "muted"; author.textContent = `by ${book.author}`;
      const available = document.createElement("p"); available.textContent = `Available copies: ${book.available_copies}`;
      const button = document.createElement("button"); button.textContent = "Select book";
      button.disabled = Number(book.available_copies) < 1;
      button.addEventListener("click", () => {
        selectedBookId = book.book_id;
        document.getElementById("borrowHelp").textContent = `Selected: ${book.title}. Enter your Member ID and use Borrow selected book below.`;
        document.getElementById("borrowButton").disabled = false;
      });
      card.append(title, author, available, button); booksEl.append(card);
    });
    if (!result.data.length) booksEl.textContent = "No matching books found.";
  } catch (error) { messageEl.textContent = error.message; }
}

async function borrowSelected() {
  const memberId = Number(document.getElementById("memberId").value);
  if (!selectedBookId || !Number.isInteger(memberId) || memberId < 1) {
    messageEl.textContent = "Select a book and enter a valid Member ID."; return;
  }
  try {
    const response = await fetch("/api/loans", {
      method: "POST", headers: {"Content-Type":"application/json"},
      body: JSON.stringify({member_id: memberId, book_id: selectedBookId})
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Borrow request failed");
    messageEl.textContent = `Book borrowed. Loan ID: ${result.loan_id}`;
    await loadBooks();
  } catch (error) { messageEl.textContent = error.message; }
}

document.getElementById("find").addEventListener("click", loadBooks);
document.getElementById("search").addEventListener("keydown", e => { if (e.key === "Enter") loadBooks(); });
const borrowButton = document.createElement("button");
borrowButton.id = "borrowButton"; borrowButton.textContent = "Borrow selected book";
borrowButton.disabled = true; borrowButton.addEventListener("click", borrowSelected);
document.querySelector(".panel").append(borrowButton);
loadBooks();
