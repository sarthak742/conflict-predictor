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


def parse_new_lines(diff_text):
    result = {}
    diff_lines = diff_text.splitlines()
    for i in range(len(diff_lines)):
        if diff_lines[i].startswith("--- "):
            old_line = diff_lines[i]

        elif diff_lines[i].startswith("+++ "):
            if old_line == "--- /dev/null":
                current_file = diff_lines[i][6:]
            else:
                current_file = old_line[6:]
            result[current_file] = {}   # dict, not list

        elif diff_lines[i].startswith("@@"):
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
            
            current_range = final
            result[current_file][current_range] = ""    # start empty

        elif diff_lines[i].startswith("+"):
            result[current_file][current_range] += diff_lines[i][1:]+ "\n"
    return result



def parse_new_ranges(diff):
    result = {}
    diff_lines = diff.splitlines()
    for i in range(len(diff_lines)):
        if diff_lines[i].startswith("--- "):
            old_line = diff_lines[i]

        elif diff_lines[i].startswith("+++ "):
            if old_line == "--- /dev/null":
                current_file = diff_lines[i][6:]
            else:
                current_file = old_line[6:]
            result[current_file] = []

        elif diff_lines[i].startswith("@@"):

                diffs=diff_lines[i].split(" ")
                new_part=diffs[2]
        
                new=new_part[1:].split(",")
        
                new_start=int(new[0])
        
                if "," in new_part:
                    new_count=int(new[1])
        
                else:
                    new_count=1
                if new_count > 0:
                    result[current_file].append((new_start, new_start+new_count-1))
                     
    return result

if __name__ == "__main__":
    text = open("tests/fixtures/pr2_two_lines.diff", encoding="utf-8").read()
    print(parse_hunks(text))