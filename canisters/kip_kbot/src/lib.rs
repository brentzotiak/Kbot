use candid::{CandidType, Deserialize};
use ic_cdk::export_candid;

#[derive(CandidType, Deserialize)]
struct MessageRequest {
    widget_key: String,
    message: String,
}

#[derive(CandidType, Deserialize)]
struct MessageResponse {
    answer: String,
    escalated: bool,
}

#[ic_cdk::update]
fn process_message(req: MessageRequest) -> MessageResponse {
    MessageResponse {
        answer: format!("KBOT received: {} (ICP stub)", req.message),
        escalated: false,
    }
}

#[ic_cdk::query]
fn get_conversations(widget_key: String) -> Vec<Conversation> {
    vec![]
}

#[derive(CandidType, Deserialize)]
struct Conversation {
    id: String,
    messages: Vec<Message>,
    escalated: bool,
}

#[derive(CandidType, Deserialize)]
struct Message {
    role: String,
    content: String,
    timestamp: u64,
}

export_candid!();
