# Security

This plugin runs programs on your computer, and it uses the key of your voice service. This is how it treats them.

- **Keys** come from the environment or from the password store of your computer. The programs never write a key into a file and never show it in a message.
- **A key goes only to the service it belongs to.** If a server sends the program to another address, the key stays behind.
- **A lesson from somebody else cannot take your key.** An address in `course.txt` is used only when it is a server on your own computer. For any other address you have to name it yourself with `--base-url`.
- **Nothing is uploaded or published.** Only the text for the voice goes to the voice service, and your sample when you clone your voice.
- **Slides and demos run in an empty browser** that is closed afterwards. A slide deck is a web page, so it can run scripts and read files. Open a deck from somebody else only if you trust them.
- **Commands** of a lesson run again only with `record.py again --yes`. Without `--yes` you see them first. A demo in `demos/` clicks and types in web pages as it is written, so read it if it is not yours.

## Report a problem

Please do not open a public issue for a security problem. Use **Report a vulnerability** in the [Security tab](https://github.com/afzalbuilds/ai-voiceover-video-course-creator/security) of this repository. Only the owner sees it.

If a key was published by accident, replace it at the service first. Deleting it from a file or from Git does not help, because copies exist.
