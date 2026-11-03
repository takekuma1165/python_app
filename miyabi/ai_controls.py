"""A manual ChatGPT bridge: create a local prompt, then validate pasted output."""
import streamlit as st
from miyabi import ai_client


def render_ai_settings():
    defaults = st.session_state.get("saved_settings", {})
    prefs = {"model": ai_client.default_model(), "enabled": False, "tone": defaults.get("tone", "")}
    st.session_state.ai_preferences = prefs
    st.info("API不要版です。①依頼文を作成 → ②ChatGPTに貼り付け → ③回答をこの画面へ貼り戻します。アプリから文章を自動送信することはありません。")
    st.caption("APIキー・API利用料金は不要です。ChatGPT自体の利用条件・回数制限はご利用プランに従います。初回のアプリ導入にはインターネットが必要です。")
    return prefs


def render_generation(request, space, scope, action):
    """Return validated text only on an explicit import; no API is called."""
    if request is None:
        return None
    prompts = space.setdefault("manual_prompts", {})
    replies = space.setdefault("manual_replies", {})
    if st.button("ChatGPT用の依頼文を作成", key=f"prepare_{scope}"):
        prompts[scope] = {"fingerprint": request.fingerprint, "prompt": ai_client.manual_prompt(request)}
        st.session_state.manual_active_request = request
    prepared = prompts.get(scope)
    if not prepared or prepared["fingerprint"] != request.fingerprint:
        st.caption("素材や条件を変えた場合は、依頼文を作り直してください。古い依頼への回答を取り込まないようにしています。")
        return None
    st.subheader("1. この依頼文をChatGPTに貼り付ける")
    st.caption("下の枠のコピーボタンで全文をコピーします。不要な個人情報が入っていないか確認して、ご自身でChatGPTへ貼り付けてください。")
    st.code(prepared["prompt"], language=None)
    st.download_button("依頼文をテキストで保存", prepared["prompt"].encode("utf-8-sig"),
                       file_name=f"miyabi_{request.kind}_prompt.txt", mime="text/plain", key=f"prompt_download_{scope}")
    st.link_button("ChatGPTを開く", "https://chatgpt.com/", key=f"chatgpt_link_{scope}")
    st.subheader("2. ChatGPTの回答を貼り戻す")
    st.caption("回答のコード枠内をすべてコピーして下へ貼り付けます。本文・文体変換・構成は通常の文章でも取り込めます。他の項目は依頼文どおりのJSON形式で取り込みます。")
    reply_key = f"manual_reply_{scope}_{request.fingerprint}"
    st.session_state.setdefault(reply_key, replies.get(request.fingerprint, ""))
    def remember():
        replies[request.fingerprint] = st.session_state[reply_key]
    answer = st.text_area("ChatGPTの回答を貼り付け", key=reply_key, height=240, on_change=remember)
    confirmed = st.checkbox("今回の依頼文への回答であることを確認しました", key=f"manual_confirm_{scope}_{request.fingerprint}")
    if st.button("回答を取り込む", disabled=not confirmed or not answer.strip(), key=f"import_{scope}", type="primary"):
        try:
            result = ai_client.parse_response(request, answer)
        except ai_client.GenerationError as exc:
            st.error(str(exc))
        else:
            prompts.pop(scope, None)
            return result
    return None
