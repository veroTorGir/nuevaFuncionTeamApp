from django.core.mail import EmailMultiAlternatives

subject, to = "Pruebita", "camilorivera108@gmail.com"
text_content = "This is an important message."
html_content = "<p>This is an <strong>important</strong> message.</p>"
msg = EmailMultiAlternatives(subject, text_content, to=[to])
msg.attach_alternative(html_content, "text/html")
msg.send()