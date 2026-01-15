let timeoutID;
let timeout = 1000; 
let lastPolledTime = Date.now(); // 0 milliseconds from 1970

function setup() {
	document.getElementById("theButton").addEventListener("click", makePost);
	timeoutID = window.setTimeout(poller, timeout);
}

function makePost(event) {
    event.preventDefault(); // Avoid reload
	console.log("Sending POST request");

    const item = document.getElementById("item").value;
    const room_id = document.getElementById("room_id").value;

    document.getElementById("timestamp").value = Date.now(); 

	fetch("/new_item", {
			method: "POST",
			headers: { "Content-type": "application/x-www-form-urlencoded; charset=UTF-8" },
			body: `item=${item}&room_id=${room_id}&lastPolledTime=${Date.now()}`
		})
		.then((response) => {
			return response.json();
		})
		.then((result) => {
			clearInput();
		})
		.catch((error) => {
            console.log("whats good")
			console.log("Error posting new items!", error);
		});


}

function poller() {
    const room_id = document.getElementById("room_id").value;

    // TODO: Check if chatroom has been deleted, and kick out user if so (redirect to home)

    let nextPolledTime = Date.now();

    console.log("Polling for new items");
    fetch(`/items/${room_id}/${lastPolledTime}`)
        .then((response) => response.json())
        .then((result) => {
            if (!result.room_exists) {
                console.log("deletion")
                window.location.href = "/home?message=deletion"; // Redirect home
                return;
            }
            if (result.page_mismatch) {
                console.log("mismatch!")
                window.location.href = "/home?message=mismatch"; // Redirect home
            }
            updateList(result.items);
            lastPolledTime = nextPolledTime;
        })
        .catch(() => {
            console.log("Error fetching items!");
        });
}

function updateList(result) {
    console.log("Updating the list");
    const list = document.getElementById("theList");

    // Append items
    for (let i = 0; i < result.length; i++) {
        addListItem(result[i]);
    }

    clearTimeout(timeoutID);
    timeoutID = window.setTimeout(poller, timeout);
}


function addListItem(item) {
    const list = document.getElementById("theList");

    const li = document.createElement("li");
    li.textContent = item.content;

    list.appendChild(li);
}

function clearInput() {
	console.log("Clearing input");
    document.getElementById("item").value = "";
}

window.addEventListener("load", setup);