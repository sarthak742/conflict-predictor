def parse_hunks(diff_text):
    result = {}
    diff_lines = diff_text.splitlines()
    for i in range(len(diff_lines)):
        if diff_lines[i].startswith("--- "):
            old_line = diff_lines[i]                       # remember the whole line

        elif diff_lines[i].startswith("+++ "):
            if old_line == "--- /dev/null":       # new file: no old name
                current_file = diff_lines[i][6:]
            else:
                current_file = old_line[6:]
            result[current_file] = []
        if diff_lines[i].startswith("@@"):
            diff_line=diff_lines[i].split(" ")
            old_part=diff_line[1]
           
            old=old_part[1:].split(",")
         
            old_start=int(old[0])
          
            if "," in old_part:
                old_count=int(old[1])
            
            else:
                old_count=1
            if old_count==0:
                final=(old_start, old_start+old_count)
            else:
                final=(old_start, old_start+old_count-1)
            result[current_file].append(final) 
    return result       

if __name__ == "__main__":
    text = open("tests/fixtures/pr2_two_lines.diff", encoding="utf-8").read()
    print(parse_hunks(text))
